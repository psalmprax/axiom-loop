"""Exact, phase-aware Clifford template execution.

Independent repeated preparations, not an unrestricted global statevector.
Terminal measurements return one uint64 word per preparation, little-endian
qubit order. The random tape supplies independent uniform bits. Unsupported
gates and unbounded templates fail closed.
"""
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
import ctypes
import os
import time
import statistics

_ARITY = dict(H=1, S=1, SDG=1, X=1, Y=1, Z=1, CX=2, CZ=2, SWAP=2)
MAX_WIDTH = 64
MAX_SLOTS = 10_000_000

def _mul(a, b):
    x, z, p = a
    u, v, q = b
    return x ^ u, z ^ v, (p + q + 2*((z & u).bit_count() & 1)) % 4

def _rref(rows, width, x_only=False):
    """Row operations on commuting Pauli generators, retaining exact signs."""
    rows = list(rows)
    rank = 0
    for bit in range(width if x_only else 2*width):
        def has(row):
            return ((row[0] | (row[1] << width)) >> bit) & 1
        pivot = next((i for i in range(rank, len(rows)) if has(rows[i])), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        for j in range(len(rows)):
            if j != rank and has(rows[j]):
                rows[j] = _mul(rows[j], rows[rank])
        rank += 1
    return tuple(rows), rank

def _validate(width, gates):
    if type(width) is not int or not 1 <= width <= MAX_WIDTH:
        raise ValueError("template width")
    if not isinstance(gates, (tuple, list)) or len(gates) > 65536:
        raise ValueError("gate budget")
    result = []
    for g in gates:
        if not isinstance(g, (tuple, list)) or not g or type(g[0]) is not str:
            raise ValueError("gate")
        arity = _ARITY.get(g[0])
        if arity is None or len(g) != arity+1:
            raise ValueError("unsupported Clifford gate or arity")
        if any(type(q) is not int or not 0 <= q < width for q in g[1:]) or len(set(g[1:])) != arity:
            raise ValueError("gate target")
        result.append(tuple(g))
    return tuple(result)

def _gate(row, g):
    x, z, p = row
    name, *qs = g
    a = 1 << qs[0]
    xa, za = bool(x & a), bool(z & a)
    if name == 'H':
        if xa != za:
            x ^= a; z ^= a
        p += 2*(xa and za)
    elif name in ('S','SDG'):
        if xa:
            z ^= a
            p += 1 if name == 'S' else 3
    elif name in ('X','Y','Z'):
        p += 2*((za if name == 'X' else xa if name == 'Z' else xa != za))
    elif name == 'CX':
        b = 1 << qs[1]
        if xa: x ^= b
        if z & b: z ^= a
    elif name == 'CZ':
        t = qs[1]
        return _gate(_gate(_gate(row, ('H', t)), ('CX', qs[0], t)), ('H', t))
    elif name == 'SWAP':
        b = 1 << qs[1]
        if xa != bool(x & b): x ^= a | b
        if za != bool(z & b): z ^= a | b
    else:
        raise ValueError("unsupported gate")
    return x, z, p % 4

@lru_cache(maxsize=256)
def _state(width, gates):
    rows = tuple((0, 1 << i, 0) for i in range(width))
    for gate in gates:
        rows = tuple(_gate(row, gate) for row in rows)
    canonical, rank = _rref(rows, width)
    if rank != width:
        raise ArithmeticError("invalid stabilizer rank")
    return canonical

@dataclass(frozen=True)
class AffineSupport:
    width: int
    base: int
    generators: tuple[int, ...]

    def __post_init__(self):
        if type(self.width) is not int or not 1<=self.width<=MAX_WIDTH:
            raise ValueError("support width")
        if type(self.base) is not int or not 0<=self.base<1<<self.width:
            raise ValueError("support base")
        if type(self.generators) is not tuple or len(self.generators)>self.width:
            raise ValueError("support generators")
        pivots={}
        for g in self.generators:
            if type(g) is not int or not 0<g<1<<self.width:
                raise ValueError("support generator")
            while g:
                p=g.bit_length()-1
                if p not in pivots:
                    pivots[p]=g
                    break
                g^=pivots[p]
            if not g:
                raise ValueError("dependent support generators")

    @property
    def rank(self):
        return len(self.generators)

    def decode(self, tape):
        """Independent scalar reference for a supplied random-bit word."""
        if type(tape) is not int or not 0 <= tape < 1<<64:
            raise ValueError("random tape word")
        word = self.base
        for i, g in enumerate(self.generators):
            if (tape >> i) & 1:
                word ^= g
        return word

def _support(rows, width):
    reduced, rank = _rref(rows, width, True)
    equations = []
    for x, z, p in reduced[rank:]:
        if x or p % 2:
            raise ArithmeticError("invalid diagonal stabilizer")
        equations.append([z, p//2])
    pivots = []
    r = 0
    for j in range(width):
        pivot = next((i for i in range(r,len(equations)) if equations[i][0] >> j & 1),None)
        if pivot is None:
            continue
        equations[r], equations[pivot] = equations[pivot], equations[r]
        for i in range(len(equations)):
            if i != r and equations[i][0] >> j & 1:
                equations[i][0] ^= equations[r][0]
                equations[i][1] ^= equations[r][1]
        pivots.append(j); r += 1
    if r != len(equations) or width-r != rank:
        raise ArithmeticError("invalid support rank")
    base = sum(rhs << j for j, (_,rhs) in zip(pivots,equations))
    generators = tuple((1 << j) | sum((1 << p) for p,(mask,_) in zip(pivots,equations) if mask >> j & 1)
                       for j in range(width) if j not in pivots)
    return AffineSupport(width,base,generators)

def _components(width, gates):
    parent = list(range(width))
    def root(a):
        while parent[a] != a:
            a = parent[a]
        return a
    for g in gates:
        if len(g) == 3:
            parent[root(g[1])] = root(g[2])
    groups = {}
    for q in range(width):
        groups.setdefault(root(q), []).append(q)
    def component(qs):
        local = {q:i for i,q in enumerate(qs)}
        word = tuple((g[0], *(local[q] for q in g[1:])) for g in gates if g[1] in local)
        return tuple(qs), _state(len(qs),word)
    return tuple(component(qs) for qs in groups.values())

def _embed(mask, addresses):
    return sum(1 << q for i,q in enumerate(addresses) if mask >> i & 1)

@dataclass(frozen=True)
class CliffordTemplate:
    width: int
    rows: tuple
    components: tuple

    @property
    def signature(self):
        return self.width, self.rows

    def expectation(self, pauli):
        """Exact expectation of a Hermitian Pauli string (q0 first)."""
        if not isinstance(pauli,str) or len(pauli)!=self.width or any(c not in 'IXYZ' for c in pauli):
            raise ValueError("Pauli string")
        x = sum(1<<i for i,c in enumerate(pauli) if c in 'XY')
        z = sum(1<<i for i,c in enumerate(pauli) if c in 'YZ')
        p = pauli.count('Y') % 4
        residual = (x,z,p)
        for row in self.rows:
            mask = row[0] | row[1] << self.width
            pivot = mask & -mask
            if (residual[0] | residual[1] << self.width) & pivot:
                residual = _mul(residual,row)
        if residual[0] or residual[1]:
            return 0
        if residual[2] not in (0,2):
            raise ArithmeticError("non-Hermitian residual")
        return 1 if residual[2]==0 else -1

    def support(self, basis=None):
        """Uniform joint outcome distribution for local X/Y/Z bases."""
        basis = 'Z'*self.width if basis is None else basis
        if not isinstance(basis,str) or len(basis)!=self.width or any(c not in 'XYZ' for c in basis):
            raise ValueError("measurement basis")
        rows = self.rows
        for i,c in enumerate(basis):
            if c=='Y':
                rows=tuple(_gate(r,('SDG',i)) for r in rows)
            if c in 'XY':
                rows=tuple(_gate(r,('H',i)) for r in rows)
        return _support(rows,self.width)

def compile_template(width,gates):
    gates = _validate(width,gates)
    components = _components(width,gates)
    rows = tuple((_embed(x,qs),_embed(z,qs),p) for qs,part in components for x,z,p in part)
    return CliffordTemplate(width,_rref(rows,width)[0],components)

def _lut(generators):
    table = np.zeros(1<<len(generators),dtype=np.uint64)
    for i,g in enumerate(generators):
        table[1<<i:1<<(i+1)] = table[:1<<i] ^ np.uint64(g)
    table.flags.writeable=False
    return table

@lru_cache(maxsize=4)
def _native(path):
    lib=ctypes.CDLL(path)
    fn=lib.vqc_affine_sample
    array=np.ctypeslib.ndpointer(dtype=np.uint64,ndim=1,flags="C_CONTIGUOUS")
    fn.argtypes=[array,ctypes.c_size_t,ctypes.c_uint64,ctypes.c_uint,ctypes.c_uint,
                 ctypes.c_uint64,array,array]
    fn.restype=None
    return fn

@lru_cache(maxsize=4)
def _compact_native(path):
    lib=ctypes.CDLL(path)
    fn=lib.vqc_affine_compact
    array=np.ctypeslib.ndpointer(dtype=np.uint64,ndim=1,flags="C_CONTIGUOUS")
    fn.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint64,ctypes.c_uint,
                 ctypes.c_uint,ctypes.c_uint64,array,array]
    fn.restype=None
    return fn

class SamplingPlan:
    """Structural dispatch; no workload timing leaks into correctness."""
    def __setattr__(self,name,value):
        if getattr(self,"_sealed",False):
            raise AttributeError("sampling plan is immutable")
        object.__setattr__(self,name,value)
    def __init__(self, support):
        if type(support) is not AffineSupport:
            raise ValueError("affine support")
        self.support = support
        self.rank = support.rank
        g = support.generators
        if not g:
            self.mode='constant'; self.tables=()
        elif g==tuple(1<<i for i in range(len(g))):
            self.mode='identity'; self.tables=()
        elif len(g)==1:
            self.mode='rank1'; self.tables=()
        elif len(g)<=12:
            self.mode='lookup'; self.tables=(_lut(g),)
        else:
            self.mode='chunk'; self.tables=tuple(_lut(g[i:i+8]) for i in range(0,len(g),8))
        if self.mode=='chunk':
            self._native_tables=np.concatenate(tuple(np.pad(t,(0,256-len(t))) for t in self.tables))
        elif self.mode=='lookup':
            self._native_tables=self.tables[0]
        else:
            self._native_tables=np.zeros(0,dtype=np.uint64)
        self._native_tables.flags.writeable=False
        self._sealed=True
    def sample(self,tape,*,native=True):
        if not isinstance(tape,np.ndarray) or tape.ndim!=1 or tape.dtype!=np.uint64 or len(tape)>MAX_SLOTS:
            raise ValueError("uint64 random tape")
        path=os.environ.get("VQC_FACTOR_NATIVE") if native else None
        if path:
            tape=np.ascontiguousarray(tape)
            out=np.empty_like(tape)
            mode=('constant','identity','rank1','lookup','chunk').index(self.mode)
            _native(path)(tape,len(tape),self.support.base,self.rank,mode,
                          self.support.generators[0] if self.rank else 0,self._native_tables,out)
            return out
        base=np.uint64(self.support.base)
        if self.mode=='constant':
            return np.full(tape.shape,base,dtype=np.uint64)
        if self.mode=='identity':
            return (tape & np.uint64((1<<self.rank)-1)) ^ base
        if self.mode=='rank1':
            return ((tape & np.uint64(1))*np.uint64(self.support.generators[0])) ^ base
        if self.mode=='lookup':
            return self.tables[0][tape & np.uint64(len(self.tables[0])-1)] ^ base
        out=np.full(tape.shape,base,dtype=np.uint64)
        for i,table in enumerate(self.tables):
            out ^= table[(tape >> np.uint64(i*8)) & np.uint64(len(table)-1)]
        return out

    def sample_random(self,count,rng,*,native=True):
        """Generate only the random bits needed (up to byte/word padding).
        No use of correlated or recycled randomness between preparations.
        """
        if type(count) is not int or not 1<=count<=MAX_SLOTS or not isinstance(rng,np.random.Generator):
            raise ValueError("count or generator")
        r=self.rank
        if r==0:
            return np.full(count,self.support.base,dtype=np.uint64)
        if r==1:
            raw=rng.integers(0,256,size=(count+7)//8,dtype=np.uint8)
        elif r<=32:
            bits=8 if r<=8 else 16 if r<=16 else 32
            raw=rng.integers(0,1<<bits,size=count,dtype=np.dtype("uint"+str(bits)))
        else:
            raw=rng.bit_generator.random_raw(count)
        path=os.environ.get("VQC_FACTOR_NATIVE") if native else None
        if path:
            out=np.empty(count,dtype=np.uint64)
            mode=('constant','identity','rank1','lookup','chunk').index(self.mode)
            _compact_native(path)(raw.ctypes.data,count,self.support.base,r,mode,
                                  self.support.generators[0],self._native_tables,out)
            return out
        if r==1:
            raw=np.unpackbits(raw,bitorder="little")[:count]
        return self.sample(raw.astype(np.uint64,copy=False),native=False)

@dataclass(frozen=True)
class CalibratedSampler:
    """Optional one-time bounded timing search on separate training RNGs.
    All candidate paths implement exactly the same output distribution.
    """
    plan: SamplingPlan
    method: str
    training_count: int
    median_ns: tuple
    calibration_ns: int

    def sample(self,count,rng):
        if type(count) is not int or not 1<=count<=MAX_SLOTS or not isinstance(rng,np.random.Generator):
            raise ValueError("count or generator")
        if self.method=="compact_native":
            return self.plan.sample_random(count,rng)
        if self.method=="compact_numpy":
            return self.plan.sample_random(count,rng,native=False)
        if self.method=="full_native":
            return self.plan.sample(rng.bit_generator.random_raw(count))
        if self.method=="full_numpy":
            return self.plan.sample(rng.bit_generator.random_raw(count),native=False)
        raise ValueError("unknown sampling method")

def calibrate(plan,count,seed=0):
    if type(plan) is not SamplingPlan or type(count) is not int or not 1<=count<=250000:
        raise ValueError("calibration budget")
    methods=["compact_numpy","full_numpy"]
    if os.environ.get("VQC_FACTOR_NATIVE"):
        methods+=["compact_native","full_native"]
    start=time.perf_counter_ns()
    rngs={m:np.random.default_rng(seed) for m in methods}
    times={m:[] for m in methods}
    for i in range(6):
        for m in methods[i%len(methods):]+methods[:i%len(methods)]:
            candidate=CalibratedSampler(plan,m,count,(),0)
            t=time.perf_counter_ns()
            candidate.sample(count,rngs[m])
            elapsed=time.perf_counter_ns()-t
            if i:times[m].append(elapsed)
    medians=tuple((m,int(statistics.median(times[m]))) for m in methods)
    best=min(medians,key=lambda pair:pair[1])[0]
    return CalibratedSampler(plan,best,count,medians,time.perf_counter_ns()-start)

class TemplateBank:
    """Canonical-state deduplication and bounded repeated independent jobs."""
    def __init__(self,slot_limit=MAX_SLOTS):
        if type(slot_limit) is not int or not 1<=slot_limit<=MAX_SLOTS:
            raise ValueError("slot limit")
        self.slot_limit=slot_limit
        self._states={}
        self._plans={}
        self._jobs=[]
        self.active=0
    @property
    def distinct_states(self): return len(self._states)
    @property
    def jobs(self): return tuple(self._jobs)
    def add(self,width,gates,copies,basis=None):
        if type(copies) is not int or copies<1:
            raise ValueError("copy count")
        template=compile_template(width,gates)
        if self.active+width*copies>self.slot_limit or len(self._jobs)>=65536:
            raise ValueError("slot or job budget")
        basis='Z'*width if basis is None else basis
        support=template.support(basis)
        key=template.signature
        plan_key=(key,basis)
        if plan_key not in self._plans:
            self._plans[plan_key]=SamplingPlan(support)
        if key not in self._states:
            self._states[key]=template
        self._jobs.append((self._states[key],self._plans[plan_key],copies))
        self.active+=width*copies
        return len(self._jobs)-1
    def sample(self,index,tape):
        if type(index) is not int or not 0<=index<len(self._jobs):
            raise ValueError("job index")
        _,plan,copies=self._jobs[index]
        if not isinstance(tape,np.ndarray) or tape.shape!=(copies,):
            raise ValueError("random tape size")
        return plan.sample(tape)

    def sample_random(self,index,rng,*,native=True):
        if type(index) is not int or not 0<=index<len(self._jobs):
            raise ValueError("job index")
        _,plan,copies=self._jobs[index]
        return plan.sample_random(copies,rng,native=native)
