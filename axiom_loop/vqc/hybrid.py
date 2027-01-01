"""Exact hybrid Clifford / sparse-tensor frame readout.

Repeated independent preparations. Local commuting restrictions of physical
measurement Paulis allow exact independent tensor-factor sampling, followed
by a binary output map. Nonlocal restrictions fall back to bounded exact
enumeration, never silently to an approximate simulator.
"""
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
import os
import ctypes
from .factorized import AffineSupport, SamplingPlan, compile_template

_ARITY={**dict.fromkeys(("H","S","SDG","X","Y","Z","T","TDG"),1),
        **dict.fromkeys(("CX","CZ","SWAP"),2),**dict.fromkeys(("CCX","CCZ"),3)}
_CLIFFORD=set(_ARITY)-{"T","TDG","CCX","CCZ"}
MAX_WIDTH=64
MAX_SLOTS=1_000_000_000
MAX_BATCH=1_000_000
MAX_FACTOR_RANK=8

class UnsupportedReadout(ValueError):
    """Exact local plan unavailable under the declared budget."""

def validate(width,gates):
    if type(width) is not int or not 1<=width<=MAX_WIDTH or not isinstance(gates,(tuple,list)) or len(gates)>4096:
        raise ValueError("template budget")
    out=[]
    for g in gates:
        if not isinstance(g,(tuple,list)) or not g or type(g[0]) is not str or _ARITY.get(g[0])!=len(g)-1 or any(type(q) is not int or not 0<=q<width for q in g[1:]) or len(set(g[1:]))!=len(g)-1:
            raise ValueError("gate domain")
        out.append(tuple(g))
    return tuple(out)

def _components(width,gates):
    parent=list(range(width))
    def root(q):
        while parent[q]!=q:
            q=parent[q]
        return q
    for _,q,*rest in gates:
        for i in rest:parent[root(i)]=root(q)
    groups={}
    for q in range(width):groups.setdefault(root(q),[]).append(q)
    for qs in groups.values():
        idx={q:i for i,q in enumerate(qs)}
        yield tuple(qs),tuple((g[0],*(idx[i] for i in g[1:])) for g in gates if g[1] in idx)

def _embed(w,qs):return sum(1<<q for i,q in enumerate(qs) if w>>i&1)

def _basis_rows(width,basis):
    return tuple(g for i,c in enumerate(basis) for g in ((("SDG",i),("H",i)) if c=="Y" else (("H",i),) if c=="X" else ()))

def _independent(cols):
    pivots={};out=[]
    for col in cols:
        v=col
        while v:
            p=v.bit_length()-1
            if p not in pivots:
                pivots[p]=v;out.append(col);break
            v^=pivots[p]
    return tuple(out)

@lru_cache(maxsize=256)
def _translation_symmetries(masses):
    """Exact probability-preserving XOR translation subgroup. The quotient
    contains nonuniform coset masses; every coset has uniform conditional
    measure over the discovered subgroup."""
    return tuple(s for s in range(len(masses)) if all(masses[i]==masses[i^s] for i in range(len(masses))))

def _fwht(vals):
    a=list(vals);k=1
    while k<len(a):
        for j in range(0,len(a),2*k):
            for i in range(j,j+k):
                x,y=a[i],a[i+k];a[i]=x+y;a[i+k]=x-y
        k*=2
    return a

@lru_cache(maxsize=256)
def _thresholds(weights):
    """Integer floor CDF thresholds; exactly aligned endpoints marked."""
    from axiom_gtc.exact_frame_simulator import CZERO
    norm=sum(weights,CZERO)
    if norm.real_sign()<=0 or any(w.real_sign()<=0 for w in weights):
        raise ValueError("categorical probability")
    cumul=CZERO;cuts=[];aligned=[];cdf=[]
    for w in weights[:-1]:
        cumul=cumul+w;cdf.append(cumul)
        target=cumul.dyadic(-64)
        lo=0;hi=1<<64
        while lo+1<hi:
            mid=(lo+hi)//2
            if (target-norm*mid).real_sign()>=0:lo=mid
            else:hi=mid
        cuts.append(lo);aligned.append(target==norm*lo)
    return norm,tuple(cdf),tuple(cuts),tuple(aligned)

@lru_cache(maxsize=4)
def _native(path):
    lib=ctypes.CDLL(path)
    f=lib.vqc_classify
    u64=np.ctypeslib.ndpointer(dtype=np.uint64,ndim=1,flags="C_CONTIGUOUS")
    u32=np.ctypeslib.ndpointer(dtype=np.uint32,ndim=1,flags="C_CONTIGUOUS")
    u8=np.ctypeslib.ndpointer(dtype=np.uint8,ndim=1,flags="C_CONTIGUOUS")
    f.argtypes=[u64,ctypes.c_size_t,u64,u8,u64,ctypes.c_size_t,u64,u32]
    f.restype=ctypes.c_size_t
    return f

@lru_cache(maxsize=256)
def _prefix_index(cuts):
    starts=np.arange(4096,dtype=np.uint64)<<np.uint64(52)
    table=np.empty(4097,dtype=np.uint16)
    table[:-1]=np.searchsorted(np.asarray(cuts,dtype=np.uint64),starts,side="right")
    table[-1]=len(cuts);table.flags.writeable=False
    return table

@lru_cache(maxsize=4)
def _native_prefix(path):
    lib=ctypes.CDLL(path);f=lib.vqc_classify_prefix
    u64=np.ctypeslib.ndpointer(dtype=np.uint64,ndim=1,flags="C_CONTIGUOUS")
    u32=np.ctypeslib.ndpointer(dtype=np.uint32,ndim=1,flags="C_CONTIGUOUS")
    u16=np.ctypeslib.ndpointer(dtype=np.uint16,ndim=1,flags="C_CONTIGUOUS")
    u8=np.ctypeslib.ndpointer(dtype=np.uint8,ndim=1,flags="C_CONTIGUOUS")
    f.argtypes=[u64,ctypes.c_size_t,u64,u8,u64,u16,u64,u32]
    f.restype=ctypes.c_size_t
    return f

@dataclass(frozen=True)
class Categorical:
    """An exact algebraic distribution over uint64 words."""
    words:tuple
    weights:tuple
    def __post_init__(self):
        if not self.words or len(self.words)!=len(self.weights) or len(self.words)>256 or any(type(w) is not int or not 0<=w<1<<64 for w in self.words) or len(set(self.words))!=len(self.words):
            raise ValueError("categorical domain")
        _thresholds(self.weights)
    def sample(self,count,rng,*,native=True):
        if type(count) is not int or not 1<=count<=MAX_BATCH or not isinstance(rng,np.random.Generator):
            raise ValueError("sample budget")
        if len(self.words)==1:return np.full(count,self.words[0],dtype=np.uint64)
        return self.decode_tape(rng.bit_generator.random_raw(count),rng,native=native)
    def decode_tape(self,tape,rng,*,native=True,method="search"):
        if not isinstance(tape,np.ndarray) or tape.ndim!=1 or tape.dtype!=np.uint64 or not 1<=len(tape)<=MAX_BATCH or not isinstance(rng,np.random.Generator) or method not in ("search","compare","binary","prefix"):
            raise ValueError("classification tape")
        norm,cdf,cuts,aligned=_thresholds(self.weights)
        if len(self.words)==1:return np.full(len(tape),self.words[0],dtype=np.uint64)
        a=np.asarray(cuts,dtype=np.uint64);words=np.asarray(self.words,dtype=np.uint64)
        path=os.environ.get("VQC_HYBRID_NATIVE") if native else None
        if path:
            tape=np.ascontiguousarray(tape)
            out=np.empty_like(tape);positions=np.empty(len(tape),dtype=np.uint32)
            aligns=np.asarray(aligned,dtype=np.uint8)
            if method=="prefix" or (method=="search" and len(a)>=7):
                n=_native_prefix(path)(tape,len(tape),a,aligns,words,_prefix_index(cuts),out,positions)
            else:n=_native(path)(tape,len(tape),a,aligns,words,len(a),out,positions)
            if n>len(tape):raise ArithmeticError("native ambiguity count")
            ambiguous=positions[:n]
        else:
            if method=="compare":
                # Exact vectorized threshold comparison; competitive on tiny alphabets.
                idx=np.zeros(len(tape),dtype=np.uint16)
                for cut in a:idx+=(tape>=cut)
            else:idx=np.searchsorted(a,tape,side="right")
            out=words[idx]
            bad=np.asarray([c for c,e in zip(cuts,aligned) if not e],dtype=np.uint64)
            ambiguous=np.flatnonzero(np.isin(tape,bad)) if len(bad) else ()
        # A nonaligned CDF boundary can lie inside exactly one 64-bit bin.
        # Refine only such bins, with independent extra bits and exact signs.
        for i in ambiguous:
            prefix=int(tape[i]);bits=64
            for _ in range(64):
                lower=sum((v.dyadic(-bits)-norm*prefix).real_sign()<=0 for v in cdf)
                upper=sum((v.dyadic(-bits)-norm*(prefix+1)).real_sign()<0 for v in cdf)
                if lower==upper:
                    out[i]=words[lower];break
                prefix=(prefix<<64)|int(rng.bit_generator.random_raw());bits+=64
            else:raise ArithmeticError("exact categorical refinement budget")
        return out

def _fuse_measurement_factors(frame,max_support):
    """Discover groups with mutually commuting restrictions. Anticommutation
    signatures are GF(2) vectors over pairs of physical readout Paulis.
    Equal signatures cancel pairwise; remaining connected signature groups
    have zero XOR because the full measured Pauli family commutes.
    Fusion is exact Cartesian tensor multiplication with a hard support cap.
    """
    from axiom_gtc.exact_frame_simulator import _mul,_normalize
    items=list(frame._factors.items());signatures=[]
    for mask,_ in items:
        rows=[(p.x&mask,p.z&mask) for p in frame._z]
        signature=0
        for i,(x,z) in enumerate(rows):
            for j,(u,v) in enumerate(rows[:i]):
                if ((x&v).bit_count()+(z&u).bit_count())&1:
                    signature|=1<<(i*(i-1)//2+j)
        signatures.append(signature)
    xor=0
    for s in signatures:xor^=s
    if xor:raise ArithmeticError("globally noncommuting readout")
    groups=[];pending={}
    for i,sig in enumerate(signatures):
        if not sig:groups.append([i])
        elif sig in pending:groups.append([pending.pop(sig),i])
        else:pending[sig]=i
    rest=list(pending.values());parent={i:i for i in rest};owner={}
    def root(i):
        while parent[i]!=i:i=parent[i]
        return i
    for i in rest:
        s=signatures[i]
        while s:
            bit=s&-s;s^=bit
            if bit in owner:parent[root(i)]=root(owner[bit])
            else:owner[bit]=i
    joined={}
    for i in rest:joined.setdefault(root(i),[]).append(i)
    groups.extend(joined.values())
    result={};total=0
    for group in groups:
        sig=0
        for i in group:sig^=signatures[i]
        if sig:raise ArithmeticError("unbalanced readout group")
        mask=0;state={0:(1,0,0,0)};exp=0
        for i in group:
            m,(other,e)=items[i]
            if len(state)*len(other)>max_support:raise UnsupportedReadout("fused factor support budget")
            state={a|b:_mul(u,v) for a,u in state.items() for b,v in other.items()}
            mask|=m;exp+=e
            if exp>32768 or any(abs(v).bit_length()>32768 for c in state.values() for v in c):
                raise UnsupportedReadout("fused coefficient budget")
        state,exp=_normalize(state,exp);total+=len(state)
        if total>max_support:raise UnsupportedReadout("fused total support budget")
        result[mask]=(state,exp)
    return result,len(items)-len(result),total

def _local_readout(frame,qs,max_rank,factors=None):
    """Split inverse physical Z observables into commuting local Pauli bases.
    Return output sign and independent exact factor distributions.
    """
    from axiom_gtc.exact_frame_simulator import Pauli,CZERO,CONE,_pauli_inner
    # Companion state access deliberately version-pinned; fail closed if the
    # exact factor partition or norm disagrees with the contract.
    factors=frame._factors if factors is None else factors
    if frame.norm_squared()!=CONE or sum(factors)!=((1<<frame.n)-1):
        raise ArithmeticError("frame normalization or partition")
    union=0;phase=[p.p for p in frame._z];uniform=[];biased=[];base=0
    ranks=[]
    for mask,(state,e) in factors.items():
        if union&mask:raise ArithmeticError("overlapping frame factors")
        union|=mask
        locals_=[Pauli(p.x&mask,p.z&mask,((p.x&p.z)&mask).bit_count()%4) for p in frame._z]
        basis=[];pivots={};combos=[]
        for q,p in enumerate(locals_):
            phase[q]-=p.p
            v=p.x|(p.z<<frame.n);comb=0
            while v:
                pivot=v.bit_length()-1
                if pivot not in pivots:
                    if any(p.anticommutes(b) for b in basis):raise UnsupportedReadout("nonlocal commuting restrictions")
                    k=len(basis)
                    if k>=max_rank:raise UnsupportedReadout("local measurement rank budget")
                    basis.append(p);pivots[pivot]=(v,comb^(1<<k));comb=1<<k;break
                row,c=pivots[pivot];v^=row;comb^=c
            combos.append(comb)
        products=[Pauli(0,0)]
        for p in basis:products += [a@p for a in products]
        cols=[0]*len(basis)
        for q,(p,comb) in enumerate(zip(locals_,combos)):
            prod=products[comb]
            if (prod.x,prod.z)!=(p.x,p.z):raise ArithmeticError("local Pauli map")
            phase[q]+=p.p-prod.p
            for k in range(len(cols)):
                if comb>>k&1:cols[k]|=1<<qs[q]
        k=len(cols);ranks.append(k)
        if not k:continue
        means=[_pauli_inner(state,e,p) for p in products]
        masses=tuple(w.dyadic(k) for w in _fwht(means))
        norm=means[0]
        if sum(masses,CZERO)!=norm or any(w.real_sign()<0 for w in masses):
            raise ArithmeticError("invalid factor probability")
        words=[0]
        for c in cols:words += [v^c for v in words]
        sym=_translation_symmetries(masses)
        generators=_independent(sym)
        if len(sym)!=1<<len(generators):
            raise ArithmeticError("probability translation group")
        uniform.extend(words[g] for g in generators)
        nonzero=[(words[i],p*len(sym)) for i,p in enumerate(masses)
                 if p!=CZERO and i==min(i^s for s in sym)]
        if sum((p for _,p in nonzero),CZERO)!=norm:
            raise ArithmeticError("quotient mass")
        if len(nonzero)==1:base^=nonzero[0][0]
        else:biased.append(Categorical(tuple(w for w,_ in nonzero),tuple(p for _,p in nonzero)))
    if union!=(1<<frame.n)-1:raise ArithmeticError("incomplete frame factors")
    for q,p in enumerate(phase):
        if p%2:raise ArithmeticError("non-Hermitian measured Pauli")
        if p%4==2:base^=1<<qs[q]
    return base,uniform,biased,tuple(ranks)

@dataclass(frozen=True)
class HybridPlan:
    width:int
    uniform:SamplingPlan
    biased:tuple
    component_sizes:tuple
    modes:tuple
    frame_metrics:tuple
    def sample(self,count,rng):
        if type(count) is not int or not 1<=count<=MAX_BATCH or not isinstance(rng,np.random.Generator):
            raise ValueError("batch budget")
        if self.uniform.rank==0 and self.biased:
            out=self.biased[0].sample(count,rng)
            out^=np.uint64(self.uniform.support.base)
            for f in self.biased[1:]:out^=f.sample(count,rng)
        else:
            out=self.uniform.sample_random(count,rng)
            for f in self.biased:out^=f.sample(count,rng)
        return out
    def exact_probabilities(self):
        """Independent full probability table for small plans; exact common
        denominator retained even if an individual factor norm is not dyadic."""
        from axiom_gtc.exact_frame_simulator import CZERO,CONE
        if self.width>8:raise ValueError("dense output certificate budget")
        size=1<<self.width
        mass=[CZERO]*size
        for word in range(1<<self.uniform.rank):
            mass[self.uniform.support.decode(word)]=CONE
        denom=CONE.dyadic(-self.uniform.rank)
        for f in self.biased:
            nxt=[CZERO]*size
            for i,a in enumerate(mass):
                if a!=CZERO:
                    for w,b in zip(f.words,f.weights):nxt[i^w]=nxt[i^w]+a*b
            mass=nxt;denom=denom*sum(f.weights,CZERO)
        if sum(mass,CZERO)!=denom:raise ArithmeticError("probability mass")
        return tuple(mass),denom
    def stream(self,copies,rng,batch=250_000):
        if type(copies) is not int or not 1<=copies or copies*self.width>MAX_SLOTS or type(batch) is not int or not 1<=batch<=MAX_BATCH:
            raise ValueError("stream budget")
        for i in range(0,copies,batch):
            yield self.sample(min(batch,copies-i),rng)

def compile_hybrid(width,gates,basis=None,*,max_support=4096,max_factor_rank=MAX_FACTOR_RANK):
    from axiom_gtc.exact_frame_simulator import FactoredFrameSimulator,CZERO,CONE
    gates=validate(width,gates)
    basis="Z"*width if basis is None else basis
    if not isinstance(basis,str) or len(basis)!=width or any(c not in "XYZ" for c in basis):raise ValueError("measurement basis")
    if type(max_support) is not int or not 64<=max_support<=65536 or type(max_factor_rank) is not int or not 1<=max_factor_rank<=MAX_FACTOR_RANK:
        raise ValueError("support budget")
    base=0;cols=[];biased=[];modes=[];sizes=[];metrics=[]
    for qs,part in _components(width,gates):
        local_basis="".join(basis[q] for q in qs);n=len(qs);sizes.append(n)
        if all(g[0] in _CLIFFORD for g in part):
            support=compile_template(n,part).support(local_basis)
            base^=_embed(support.base,qs);cols.extend(_embed(g,qs) for g in support.generators)
            modes.append("clifford-affine");continue
        ops=part+_basis_rows(n,local_basis)
        frame=FactoredFrameSimulator(n,max_support=max_support,max_total_support=max_support,max_steps=max(1,len(ops))).run(ops)
        if frame.norm_squared()!=CONE:raise ArithmeticError("unnormalized frame")
        try:
            merges=0;total=frame.support
            try:a,g,f,ranks=_local_readout(frame,qs,max_factor_rank)
            except UnsupportedReadout:
                factors,merges,total=_fuse_measurement_factors(frame,max_support)
                if not merges:raise
                a,g,f,ranks=_local_readout(frame,qs,max_factor_rank,factors)
            base^=a;cols.extend(g);biased.extend(f)
            modes.append("factor-fused-exact" if merges else "factor-local-exact")
            metrics.append({**frame.metrics(),"local_measurement_ranks":ranks,
                            "measurement_factor_merges":merges,"measurement_support":total})
        except UnsupportedReadout:
            if n>8:raise ValueError("nonlocal exact readout exceeds dense fallback budget")
            masses=tuple(frame.basis_probability(i) for i in range(1<<n))
            if sum(masses,CZERO)!=CONE or any(p.real_sign()<0 for p in masses):raise ArithmeticError("fallback mass")
            nz=[(_embed(i,qs),p) for i,p in enumerate(masses) if p!=CZERO]
            if len(nz)==1:base^=nz[0][0]
            else:biased.append(Categorical(tuple(w for w,p in nz),tuple(p for w,p in nz)))
            modes.append("exact-enumerated");metrics.append(frame.metrics())
    return HybridPlan(width,SamplingPlan(AffineSupport(width,base,_independent(cols))),tuple(biased),tuple(sizes),tuple(modes),tuple(metrics))

def exact_expectation(width,gates,pauli,*,max_support=4096):
    from axiom_gtc.exact_frame_simulator import FactoredFrameSimulator,CONE
    gates=validate(width,gates)
    if not isinstance(pauli,str) or len(pauli)!=width or any(c not in "IXYZ" for c in pauli):raise ValueError("observable")
    f=FactoredFrameSimulator(width,max_support=max_support,max_total_support=max_support,max_steps=max(1,len(gates))).run(gates)
    if f.norm_squared()!=CONE:raise ArithmeticError("norm")
    x=sum(1<<q for q,c in enumerate(pauli) if c in "XY")
    z=sum(1<<q for q,c in enumerate(pauli) if c in "YZ")
    return f.pauli_expectation(x,z)

def portfolio_expectation(width,gates,pauli,*,max_support=4096,max_bond=16,
                          tensor_crosscheck=False,allow_numeric=False):
    """Exact-first expectation portfolio. Numeric MPS runs only on explicit
    request; its truncation diagnostic is not a certified roundoff bound.
    A numerical-only result is never marked exact.
    """
    gates=validate(width,gates)
    if type(tensor_crosscheck) is not bool or type(allow_numeric) is not bool:
        raise ValueError("portfolio flags")
    if type(max_support) is not int or not 64<=max_support<=65536 or type(max_bond) is not int or not 1<=max_bond<=64:
        raise ValueError("portfolio budget")
    if not isinstance(pauli,str) or len(pauli)!=width or any(c not in "IXYZ" for c in pauli):
        raise ValueError("observable")
    result={"scope":"exact frame", "exact":None}
    try:
        val=exact_expectation(width,gates,pauli,max_support=max_support)
        result["exact"]=val.json()
    except ValueError as e:
        if not allow_numeric:raise
        result.update(scope="numerical-only, not certified",exact_unavailable=str(e))
        val=None
    if tensor_crosscheck or val is None:
        from axiom_gtc.qwp_quantum_processor import execute,compile_gates
        m=execute(compile_gates(width,gates),backend="mps",max_bond=max_bond)
        operators={"X":np.array([[0,1],[1,0]],complex),"Y":np.array([[0,-1j],[1j,0]],complex),
                   "Z":np.diag([1,-1]).astype(complex)}
        v=m.expectation_product({q:operators[c] for q,c in enumerate(pauli) if c!="I"})
        if not np.isfinite(v):raise ArithmeticError("nonfinite tensor expectation")
        result["tensor"]={"real":float(v.real),"imag":float(v.imag),"bond":m.max_actual_bond,
                          "stored_amplitudes":m.stored_amplitudes,"norm":m.norm_squared(),
                          "discarded_norm_sum":m.discarded_norm_sum}
        if val is not None:
            result["tensor"]["exact_difference"]=abs(v-complex(val))
            # Diagnostic admission only: numerical disagreement never replaces
            # the certified exact result.
            result["tensor"]["agrees_1e-10"]=abs(v-complex(val))<=1e-10
    return result
