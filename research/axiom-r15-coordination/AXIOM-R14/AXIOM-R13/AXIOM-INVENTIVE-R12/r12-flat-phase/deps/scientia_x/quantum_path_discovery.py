"""Exact adaptive character-sum simulation of generic unitary circuits.

The compiler builds affine output constraints and a sparse Z8 Boolean phase
polynomial. This is a path-sum method, not a new general simulation theorem.
At query time it solves output constraints, discovers independent components,
eliminates Clifford variables via exact Gauss sum identities, and branches
only over residual non-Clifford variables. Exact Z[zeta8] integer arithmetic
preserves amplitudes and probabilities; admission is resource-bounded.
"""
from dataclasses import dataclass, field
from collections.abc import Mapping
from collections import Counter
from itertools import combinations
import cmath
import math
import random

class ResourceLimit(RuntimeError):
    """No approximation is returned when a declared resource budget fails."""

ONE=(1,0,0,0)
ZERO=(0,0,0,0)

def zeta(power):
    power%=8
    q=[0]*4;q[power%4]=1 if power<4 else -1
    return tuple(q)

def radd(a,b):return tuple(x+y for x,y in zip(a,b))
def rmul(a,b):
    out=[0]*4
    for i,x in enumerate(a):
        if not x:continue
        for j,y in enumerate(b):
            if y:
                k=i+j;out[k%4]+=x*y if k<4 else -x*y
    return tuple(out)
def scale(a,n):return tuple(x*n for x in a)

def real_sign(a,b):
    """Sign of a + b sqrt(2), over exact integer arithmetic."""
    if not b:return (a>0)-(a<0)
    if not a:return (b>0)-(b<0)
    if a>0 and b>0:return 1
    if a<0 and b<0:return -1
    if a>0:return 1 if a*a>2*b*b else -1
    return 1 if 2*b*b>a*a else -1

def real_pair(r):
    a,b,c,d=r
    if c or b+d!=0:raise ArithmeticError("not a real cyclotomic integer")
    return a,b

def exact_bernoulli(numerator,denominator,getbit,max_bits=256):
    """Bernoulli ratio from nonnegative real cyclotomic integer numerators.

    Reveal a uniform random dyadic interval until it lies wholly on one side
    of the exact threshold numerator/denominator. Irrational thresholds are
    compared by sign of a+b sqrt(2); no floating-point rounding is used.
    """
    a,b=real_pair(numerator);c,d=real_pair(denominator)
    if real_sign(c,d)<=0 or real_sign(a,b)<0 or real_sign(c-a,d-b)<0:raise ValueError("invalid probability ratio")
    if not a and not b:return 0,0
    if a==c and b==d:return 1,0
    if type(max_bits)!=int or max_bits<1:raise ValueError("random bit cap")
    lo=0
    for k in range(1,max_bits+1):
        bit=getbit()
        if type(bit) not in (int,bool) or bit not in (0,1):raise ValueError("random bit")
        lo=2*lo+bit
        num_a,num_b=a<<k,b<<k
        if real_sign(num_a-lo*c,num_b-lo*d)<=0:return 0,k
        if real_sign(num_a-(lo+1)*c,num_b-(lo+1)*d)>=0:return 1,k
    raise ResourceLimit("exact Bernoulli random-bit cap exceeded")

def bits(mask):
    while mask:
        l=mask&-mask
        yield l.bit_length()-1
        mask^=l

def addterm(out,mask,c):
    v=(out.get(mask,0)+c)%8
    if v:out[mask]=v
    else:out.pop(mask,None)

def check_poly(p,limit):
    if len(p)>limit:raise ResourceLimit("phase term budget exceeded")

def parity_poly(aff,weight=1,limit=200_000):
    """Exact affine parity as a squarefree Boolean polynomial modulo eight."""
    mask,c=aff;out={}
    if c:addterm(out,0,weight)
    sign=-1 if c else 1;vs=tuple(bits(mask))
    for d,w in ((1,1),(2,-2),(3,4)):
        coeff=(sign*weight*w)%8
        if not coeff:continue
        if math.comb(len(vs),d)>limit:raise ResourceLimit("affine parity expansion budget exceeded")
        for a in combinations(vs,d):addterm(out,sum(1<<j for j in a),coeff)
    check_poly(out,limit)
    return out

def pmul(p,q,limit):
    if len(p)*len(q)>32*limit:raise ResourceLimit("phase expansion work budget exceeded")
    out={}
    for a,c in p.items():
        for b,d in q.items():addterm(out,a|b,c*d)
        check_poly(out,limit)
    return out

def relevant_parity(aff,weight,limit):
    divisor=math.gcd(weight,8)
    if divisor==8:return {}
    return {m:c//divisor for m,c in parity_poly(aff,divisor,limit).items()}

def factor_phase(affines,weight,limit):
    # Starting with weight reduces unnecessary cubic terms for Clifford phases.
    out={0:weight%8} if weight%8 else {}
    for a in affines:out=pmul(out,relevant_parity(a,weight,limit),limit)
    return out

def accumulate(p,q,weight=1,limit=200_000):
    for m,c in q.items():addterm(p,m,weight*c)
    check_poly(p,limit)

def subst(p,mapping,limit):
    """Substitute all old Boolean variables through new affine expressions."""
    out={};cache={}
    if all(m.bit_count()<=1 and not (m and c) for m,c in mapping.values()):
        # Each substitution is a constant or positive variable. Monomial
        # products stay monomials (Boolean idempotency), no expansion.
        zero=sum(1<<j for j,(m,c) in mapping.items() if not m and not c)
        mapped=sum(1<<j for j in mapping)
        for m,c in p.items():
            if m&zero:continue
            t=m&~mapped
            for j in bits(m&mapped):t|=mapping[j][0]
            addterm(out,t,c)
        return out
    for m,c in p.items():
        if not m:addterm(out,0,c);continue
        if all(j not in mapping for j in bits(m)):addterm(out,m,c);continue
        q={0:c}
        for j in bits(m):
            if j in mapping:
                k=(mapping[j],math.gcd(c,8))
                if k not in cache:cache[k]=relevant_parity(k[0],k[1],limit)
                q=pmul(q,cache[k],limit)
            else:q=pmul(q,{1<<j:1},limit)
            if not q:break
        accumulate(out,q,limit=limit)
    check_poly(out,limit)
    return out

def solve_affine(n,equations):
    """Solve exact GF2 equalities, preserving original free variable labels."""
    rows={}
    for mask,rhs in equations:
        if mask<0 or mask>>n or rhs not in (0,1):raise ValueError("invalid equation")
        while mask:
            p=mask.bit_length()-1
            if p not in rows:
                rows[p]=(mask,rhs);break
            m,c=rows[p];mask^=m;rhs^=c
        else:
            if rhs:return None
    mapping={};active=(1<<n)-1
    for p,(m,c) in sorted(rows.items()):
        active^=1<<p;z=m^(1<<p)
        for j in tuple(bits(z)):
            if j in mapping:
                v,b=mapping[j];z^=(1<<j)^v;c^=b
        mapping[p]=(z,c)
    return active,mapping

def components(p,active):
    """Union-find over phase monomials, returning factor bags in one pass."""
    parent={}
    def root(j):
        while parent[j]!=j:
            parent[j]=parent[parent[j]];j=parent[j]
        return j
    for m in p:
        if not m:continue
        vs=tuple(bits(m))
        for j in vs:parent.setdefault(j,j)
        r=root(vs[0])
        for j in vs[1:]:
            t=root(j)
            if r!=t:parent[t]=r
    groups={};bags={}
    for j in parent:
        r=root(j);groups[r]=groups.get(r,0)|(1<<j)
    used=0
    for g in groups.values():used|=g
    if used&~active:raise ArithmeticError("phase references inactive variable")
    for m,v in p.items():
        if m:bags.setdefault(root((m&-m).bit_length()-1),{})[m]=v
    return [(g,bags[r]) for r,g in groups.items()],active^used

def _quadratic_sum(p,active,ctx):
    """Exact graph Gauss sum over i^(L*x + 2 sum E*x*x).

    Odd local coefficients yield a square-root Gaussian factor and toggle
    the neighbor clique. Even coefficients impose a parity constraint;
    eliminate a second variable directly, without polynomial re-expansion.
    """
    adj={j:0 for j in bits(active)};lin=dict.fromkeys(adj,0)
    for m,c in p.items():
        if not m:continue
        d=m.bit_count()
        if d==1 and not c%2:lin[m.bit_length()-1]=c//2
        elif d==2 and c==4:
            j,k=bits(m);adj[j]|=1<<k;adj[k]|=1<<j
        else:return None
    ctx.quadratic_fast_calls+=1;ctx.quadratic_vertices+=len(adj)
    out=ONE;phase=0
    while adj:
        j=next(iter(adj))
        if adj[j].bit_count()>3:j=min(adj,key=lambda k:adj[k].bit_count())
        a=lin.pop(j);A=adj.pop(j);v=1<<j
        for k in bits(A):adj[k]^=v
        if a%2:
            ctx.gauss_eliminations+=1
            out=rmul(out,radd(ONE,zeta(2*a)))
            # i^(-a*parity(A)) = product i^(-a*x) (-1)^(pair terms).
            for k in bits(A):
                lin[k]=(lin[k]-a)%4;adj[k]^=A^(1<<k)
        else:
            ctx.constraints_eliminated+=1
            rhs=a//2
            if not A:
                if rhs:return ZERO
                out=scale(out,2);continue
            k=min(bits(A),key=lambda t:adj[t].bit_count());u=1<<k
            A^=u;B=adj.pop(k);b=lin.pop(k)
            for t in bits(B):adj[t]^=u
            out=scale(out,2)
            # Replace y by rhs XOR parity(A). Linear b*y contributes
            # constant b*rhs, signed linears and (if b odd) clique.
            phase=(phase+b*rhs)%4
            sign=1-2*rhs
            for t in bits(A):
                lin[t]=(lin[t]+b*sign)%4
                if b%2:adj[t]^=A^(1<<t)
            # 2*y*parity(B): GF2 multiplication, repeated pairs cancel,
            # self-products and rhs*B become linear terms.
            for t in bits(B):
                if rhs:lin[t]=(lin[t]+2)%4
                if A>>t&1:lin[t]=(lin[t]+2)%4
                adj[t]^=A&~(1<<t)
            for t in bits(A):adj[t]^=B&~(1<<t)
    return rmul(out,zeta(2*phase))

@dataclass
class _Context:
    branch_budget:int
    term_budget:int
    recursion_limit:int
    max_recursion_depth:int=0
    branches:int=0
    gauss_eliminations:int=0
    constraints_eliminated:int=0
    component_splits:int=0
    free_factors:int=0
    max_terms:int=0
    memo_hits:int=0
    memo_terms:int=0
    quadratic_fast_calls:int=0
    quadratic_vertices:int=0

def _sum(p,active,ctx,memo,depth=0):
    if depth>ctx.recursion_limit:raise ResourceLimit("recursion depth budget exceeded")
    ctx.max_recursion_depth=max(ctx.max_recursion_depth,depth)
    ctx.max_terms=max(ctx.max_terms,len(p))
    if not active:
        if any(p.keys()-{0}):raise ArithmeticError("nonconstant scalar")
        return zeta(p.get(0,0))
    c=p.get(0,0);p={m:v for m,v in p.items() if m}
    key=(active,tuple(sorted(p.items())))
    if key in memo:
        ctx.memo_hits+=1;return rmul(zeta(c),memo[key])
    fast=_quadratic_sum(p,active,ctx)
    if fast is not None:return rmul(zeta(c),fast)
    groups,free=components(p,active)
    if not groups:
        ctx.free_factors+=active.bit_count();out=scale(ONE,1<<active.bit_count())
    elif len(groups)>1 or free:
        ctx.component_splits+=max(0,len(groups)-1)
        ctx.free_factors+=free.bit_count()
        out=scale(ONE,1<<free.bit_count())
        for g,bag in groups:
            a=_sum(bag,g,ctx,memo,depth+1)
            out=rmul(out,a)
            if not any(out):break
    else:
        incident={j:[] for j in bits(active)}
        for m,v in p.items():
            for j in bits(m):incident[j].append((m,v))
        opts=[]
        for j,terms in incident.items():
            v=1<<j;a=p.get(v,0)
            if a%2:continue
            if any(m!=v and (m.bit_count()!=2 or k!=4) for m,k in terms):continue
            nbr=0
            for m,k in terms:
                if m!=v:nbr|=m^v
            opts.append((nbr.bit_count(),j,a,nbr))
        if opts:
            _,j,a,nbr=min(opts)
            v=1<<j;q={m:k for m,k in p.items() if not m&v}
            if a in (2,6):
                ctx.gauss_eliminations+=1
                accumulate(q,parity_poly((nbr,0),8-a,ctx.term_budget),limit=ctx.term_budget)
                out=rmul(radd(ONE,zeta(a)),_sum(q,active^v,ctx,memo,depth+1))
            else:
                ctx.constraints_eliminated+=1
                rhs=a//4
                if not nbr:
                    out=scale(_sum(q,active^v,ctx,memo,depth+1),2) if not rhs else ZERO
                else:
                    # Sum over v enforces parity(nbr)==rhs. Solve for a
                    # low-incidence neighbor to contain substitution growth.
                    j2=min(bits(nbr),key=lambda k:(len(incident[k]),k));u=1<<j2
                    q=subst(q,{j2:(nbr^u,rhs)},ctx.term_budget)
                    out=scale(_sum(q,active^v^u,ctx,memo,depth+1),2)
        else:
            if ctx.branches>=ctx.branch_budget:raise ResourceLimit("residual branch budget exceeded")
            ctx.branches+=1
            # This degree-guided heuristic aims to eliminate many nonlinear
            # factors and open new Clifford eliminations, not prove optimality.
            j=max(incident,key=lambda k:(sum(m.bit_count()*(v%4!=0 or m.bit_count()>2) for m,v in incident[k]),-len(incident[k]),-k))
            v=1<<j
            p0={m:k for m,k in p.items() if not m&v};p1=dict(p0)
            for m,k in incident[j]:addterm(p1,m^v,k)
            out=radd(_sum(p0,active^v,ctx,memo,depth+1),_sum(p1,active^v,ctx,memo,depth+1))
    if len(memo)<4096 and ctx.memo_terms+len(p)<100_000:
        memo[key]=out;ctx.memo_terms+=len(p)
    return rmul(zeta(c),out)

@dataclass(frozen=True)
class ExactQuery:
    numerator:tuple
    hadamards:int
    stats:dict
    def complex_value(self):
        # ldexp avoids intermediate overflow for a large exact integer.
        if not any(self.numerator):return 0j
        z=cmath.exp(1j*math.pi/4)
        shift=max(abs(a).bit_length() for a in self.numerator)-53
        shift=max(0,shift)
        # Shift uniformly for safe approximate visualization; exact numerator
        # and normalization remain unchanged.
        f=math.ldexp(1.0,shift-self.hadamards//2)/(math.sqrt(2) if self.hadamards%2 else 1)
        return sum(complex((abs(a)>>shift)*(-1 if a<0 else 1))*z**i for i,a in enumerate(self.numerator))*f

@dataclass
class PathCircuit:
    n:int
    outputs:tuple
    phase:dict
    hadamards:int
    gate_count:int
    term_budget:int
    _factors:tuple=field(default=(),repr=False)

    def _query(self,p,n,eq,normalizer,branch_budget,recursion_limit,mode):
        if type(branch_budget)!=int or branch_budget<0:raise ValueError("branch budget")
        if type(recursion_limit)!=int or not 1<=recursion_limit<=400:raise ValueError("recursion limit 1..400")
        affine=solve_affine(n,eq)
        if affine is None:
            return ExactQuery(ZERO,normalizer,{'mode':mode,'support_rejected':True,'branches':0,
                'path_variables':n,'constrained_variables':0,'free_variables':0,'phase_terms':len(p)})
        active,mapping=affine
        q=subst(p,mapping,self.term_budget)
        ctx=_Context(branch_budget,self.term_budget,recursion_limit)
        numerator=_sum(q,active,ctx,{})
        return ExactQuery(numerator,normalizer,{'mode':mode,'support_rejected':False,
            'path_variables':n,'constrained_variables':len(mapping),'free_variables':active.bit_count(),
            'phase_terms':len(p),'restricted_terms':len(q),'branches':ctx.branches,
            'gauss_eliminations':ctx.gauss_eliminations,'constraints_eliminated':ctx.constraints_eliminated,
            'component_splits':ctx.component_splits,'free_factors':ctx.free_factors,
            'max_terms':ctx.max_terms,'memo_hits':ctx.memo_hits,'max_recursion_depth':ctx.max_recursion_depth,
            'quadratic_fast_calls':ctx.quadratic_fast_calls,'quadratic_vertices':ctx.quadratic_vertices})

    def packed_payload_bytes(self):
        # A fixed-width encoding of the affine masks/offsets and phase masks/
        # coefficients; excludes format headers, Python object overhead, and
        # temporary query work. Report as an encoding estimate only.
        mask_bytes=(self.hadamards+7)//8
        return (self.n+len(self.phase))*(mask_bytes+1)

    def amplitude(self,index,branch_budget=100_000,recursion_limit=256):
        if type(index)!=int or not 0<=index<1<<self.n:raise ValueError("basis index")
        eq=[(m,(index>>i&1)^c) for i,(m,c) in enumerate(self.outputs)]
        return self._query(self.phase,self.hadamards,eq,self.hadamards,branch_budget,recursion_limit,'amplitude')

    def _factor_observable(self,requests,branch_budget,recursion_limit,mode):
        if type(branch_budget)!=int or branch_budget<0:raise ValueError("branch budget")
        if type(recursion_limit)!=int or not 1<=recursion_limit<=400:raise ValueError("recursion limit 1..400")
        num=ONE;remaining=branch_budget;touched=0;free=0;stats={}
        for wires,f in self._factors:
            local={i:requests[j] for i,j in enumerate(wires) if j in requests}
            if not local:
                free+=f.hadamards;continue
            touched+=1
            q=(f.marginal(local,remaining,recursion_limit) if mode=='marginal'
               else f.pauli(tuple(local.items()),remaining,recursion_limit))
            num=rmul(num,q.numerator);remaining-=q.stats.get('branches',0)
            for k,v in q.stats.items():
                if type(v)==int:
                    stats[k]=max(stats.get(k,0),v) if k.startswith('max_') else stats.get(k,0)+v
            if not any(num):
                # exact zero annihilates all remaining factors
                break
        stats.update(mode=mode,branches=branch_budget-remaining,
                     tensor_factors=len(self._factors),queried_factors=touched,
                     omitted_hadamards=free,support_rejected=False)
        return ExactQuery(scale(num,1<<free),2*self.hadamards,stats)

    def marginal(self,assignments,branch_budget=100_000,recursion_limit=256):
        """Exact basis-measurement probability for partial output assignment."""
        if not isinstance(assignments,Mapping):raise ValueError("partial assignment must be a mapping")
        assignments=dict(assignments)
        if any(type(j)!=int or not 0<=j<self.n or type(v) not in (int,bool) or v not in (0,1) for j,v in assignments.items()):raise ValueError("partial assignment")
        if self._factors:return self._factor_observable(assignments,branch_budget,recursion_limit,'marginal')
        h=self.hadamards
        q=dict(self.phase);accumulate(q,{m<<h:v for m,v in self.phase.items()},weight=-1,limit=self.term_budget)
        eq=[]
        for j,(m,c) in enumerate(self.outputs):
            eq.append((m^(m<<h),0))
            if j in assignments:eq.append((m,assignments[j]^c))
        result=self._query(q,2*h,eq,2*h,branch_budget,recursion_limit,'marginal')
        a,b,c,d=result.numerator
        if c or b+d!=0 or real_sign(a,b)<0 or real_sign((1<<h)-a,-b)<0:
            raise ArithmeticError("marginal is not in [0,1]")
        return result

    def sample(self,shots=1,wires=None,*,seed=0,branch_budget=100_000,
               recursion_limit=256,query_limit=10_000,random_bit_cap=256):
        """Generate exact computational measurement samples with prefix cache.

        Bit order is the supplied wire order (first wire is least significant
        bit of the returned label). A fresh marginal is evaluated only for an
        unseen prefix. All sampling probabilities use the same exact ring;
        seeded random bits are pseudorandom; no floating-point conditional
        probability is formed. A cap failure returns no partial result.
        """
        if type(shots)!=int or not 1<=shots<=4096:raise ValueError("shots 1..4096")
        if type(seed)!=int or seed<0:raise ValueError("nonnegative sampling seed")
        if type(branch_budget)!=int or branch_budget<0 or type(recursion_limit)!=int or not 1<=recursion_limit<=400:raise ValueError("sampling solver limits")
        wires=tuple(range(self.n)) if wires is None else tuple(wires)
        if len(set(wires))!=len(wires) or any(type(j)!=int or not 0<=j<self.n for j in wires):raise ValueError("measurement wires")
        if type(query_limit)!=int or not 0<=query_limit<=100_000 or type(random_bit_cap)!=int or not 1<=random_bit_cap<=4096:raise ValueError("sampling cap")
        rng=random.Random(seed);cache={};samples=[];queries=branches=hits=random_bits=0
        # The requested wire order is preserved globally; only conditional
        # state and cache keys are local to independently unitary factors.
        factors=self._factors or ((tuple(range(self.n)),self),)
        locate={j:(f,k) for f,(ww,c) in enumerate(factors) for k,j in enumerate(ww)}
        orders=[[] for _ in factors]
        schedule=[]
        for j in wires:
            f,k=locate[j];order=orders[f]
            schedule.append((f,len(order),k));order.append(k)
        for _ in range(shots):
            parents=[(1<<c.hadamards,0,0,0) for _,c in factors]
            local_labels=[0]*len(factors);label=0
            for pos,(f,k,j) in enumerate(schedule):
                c=factors[f][1];local=local_labels[f]
                prefix=(f,k,local)
                if prefix in cache:p1=cache[prefix];hits+=1
                else:
                    if queries>=query_limit:raise ResourceLimit("sampling marginal query budget exceeded")
                    assignment={i:(local>>p)&1 for p,i in enumerate(orders[f][:k])};assignment[j]=1
                    m=c.marginal(assignment,branch_budget=branch_budget,recursion_limit=recursion_limit)
                    if m.hadamards!=2*c.hadamards:raise ArithmeticError("sampling denominator mismatch")
                    p1=m.numerator;cache[prefix]=p1;queries+=1;branches+=m.stats.get('branches',0)
                parent=parents[f]
                bit,n=exact_bernoulli(p1,parent,lambda:rng.getrandbits(1),random_bit_cap)
                random_bits+=n
                parents[f]=p1 if bit else radd(parent,scale(p1,-1))
                if real_sign(*real_pair(parents[f]))<=0:raise ArithmeticError("sampled zero-probability prefix")
                local_labels[f]|=bit<<k;label|=bit<<pos
            samples.append(label)
        return {'wires':wires,'labels':samples,'counts':dict(sorted(Counter(samples).items())),
                'stats':{'shots':shots,'marginal_queries':queries,'prefix_cache_hits':hits,'total_branches':branches,'random_bits':random_bits,
                         'sampling_factors':len(factors),'queried_factors':sum(bool(o) for o in orders)},
                'exact_conditionals':True,'pseudorandom_seed':seed}

    def pauli(self,paulis,branch_budget=100_000,recursion_limit=256):
        """Exact expectation of a Hermitian tensor-product Pauli observable."""
        paulis=tuple(paulis)
        if len({q for q,s in paulis})!=len(paulis) or any(type(q)!=int or not 0<=q<self.n or s not in ('X','Y','Z','I') for q,s in paulis):
            raise ValueError("Pauli observable")
        if self._factors:return self._factor_observable(dict((j,s) for j,s in paulis if s!='I'),branch_budget,recursion_limit,'pauli')
        h=self.hadamards;flip={j for j,s in paulis if s in ('X','Y')}
        q=dict(self.phase);accumulate(q,{m<<h:v for m,v in self.phase.items()},weight=-1,limit=self.term_budget)
        addterm(q,0,2*sum(s=='Y' for j,s in paulis))
        for j,s in paulis:
            if s in ('Z','Y'):accumulate(q,parity_poly(self.outputs[j],4,self.term_budget),limit=self.term_budget)
        eq=[(m^(m<<h),int(j in flip)) for j,(m,c) in enumerate(self.outputs)]
        result=self._query(q,2*h,eq,2*h,branch_budget,recursion_limit,'pauli')
        a,b,c,d=result.numerator
        if c or b+d!=0:raise ArithmeticError("Hermitian Pauli expectation not real")
        return result

def compile_circuit(n,gates,*,initial_basis=0,term_budget=200_000,max_paths=4096):
    if type(n)!=int or not 1<=n<=512:raise ValueError("circuit width")
    if type(term_budget)!=int or term_budget<1 or type(max_paths)!=int or max_paths<0:raise ValueError("resource budget")
    if type(initial_basis)!=int or not 0<=initial_basis<1<<n:raise ValueError("initial computational basis")
    x=[(0,(initial_basis>>j)&1) for j in range(n)];p={};h=0;count=0
    links=list(range(n));owners=[]
    def root(j):
        while links[j]!=j:
            links[j]=links[links[j]];j=links[j]
        return j
    arity={'H':1,'X':1,'Y':1,'S':1,'SDG':1,'T':1,'TDG':1,'Z':1,'CX':2,'CZ':2,'SWAP':2,'CCZ':3,'CCX':3}
    def apply(g):
        nonlocal h
        op,*q=g
        if op=='P8':
            if len(q)!=2 or type(q[0])!=int or not 0<=q[0]<n or type(q[1])!=int:raise ValueError("malformed P8 gate")
            accumulate(p,parity_poly(x[q[0]],q[1]%8,term_budget),limit=term_budget)
            return
        if op=='CNOT':op='CX'
        if op not in arity or len(q)!=arity[op] or len(set(q))!=len(q) or any(type(j)!=int or not 0<=j<n for j in q):raise ValueError("unsupported or malformed gate")
        if len(q)>1:
            a=root(q[0])
            for j in q[1:]:links[root(j)]=a
        if op=='CCX':
            a,b,c=q
            apply(('H',c));apply(('CCZ',a,b,c));apply(('H',c))
        elif op=='H':
            j=q[0]
            if h>=max_paths:raise ResourceLimit("path variable budget exceeded")
            v=(1<<h,0);h+=1;owners.append(j)
            accumulate(p,factor_phase((x[j],v),4,term_budget),limit=term_budget);x[j]=v
        elif op in ('X','Y'):
            j=q[0];m,c=x[j]
            if op=='Y':
                addterm(p,0,2);accumulate(p,parity_poly((m,c),4,term_budget),limit=term_budget)
            x[j]=(m,c^1)
        elif op=='CX':
            a,b=q;m,c=x[a];w,d=x[b];x[b]=(m^w,c^d)
        elif op=='SWAP':
            a,b=q;x[a],x[b]=x[b],x[a]
        else:
            weight={'S':2,'SDG':6,'T':1,'TDG':7,'Z':4,'CZ':4,'CCZ':4}[op]
            accumulate(p,factor_phase(tuple(x[j] for j in q),weight,term_budget),limit=term_budget)
    for g in gates:
        count+=1;apply(tuple(g))
    circuit=PathCircuit(n,tuple(x),p,h,count,term_budget)
    wirebags={}
    for j in range(n):wirebags.setdefault(root(j),[]).append(j)
    if len(wirebags)>1:
        paths={r:[] for r in wirebags}
        for j,q in enumerate(owners):paths[root(q)].append(j)
        remap={j:1<<i for bag in paths.values() for i,j in enumerate(bag)}
        def compact(m):
            return sum(remap[j] for j in bits(m))
        polys={r:{} for r in wirebags}
        # Global constant phases cancel in all observables.
        for m,v in p.items():
            if m:
                r=root(owners[(m&-m).bit_length()-1]);polys[r][compact(m)]=v
        circuit._factors=tuple((tuple(w),PathCircuit(len(w),tuple((compact(x[j][0]),x[j][1]) for j in w),
                                              polys[r],len(paths[r]),0,term_budget)) for r,w in wirebags.items())
    return circuit
