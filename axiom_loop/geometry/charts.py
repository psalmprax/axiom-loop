"""Exact finite Boolean functional geometry.

A chart is an affine function span on the *entire* input domain. Adding one
product coordinate extends the chart by at most one independent function;
coordinates differing by a known affine function describe the same extension.
Search is explicitly bounded, never interpreted as an unrestricted proof.
"""
from dataclasses import dataclass,asdict
from itertools import combinations
from functools import lru_cache

def truth(n):
    if not 1<=n<=6:raise ValueError("supported domain: one to six input bits")
    return [(1<<(1<<n))-1]+[sum(((x>>j)&1)<<x for x in range(1<<n))for j in range(n)]
def combine(v,m):
    if not isinstance(m,int) or m<0 or m.bit_length()>len(v):raise ValueError("coordinate mask")
    z=0
    while m:
        k=(m&-m).bit_length()-1;z^=v[k];m^=1<<k
    return z

class Basis:
    def __init__(self,values=()):
        self.rows={}
        for i,v in enumerate(values):self.add(v,1<<i)
    def reduce(self,v,m=0):
        for k in sorted(self.rows,reverse=True):
            if v>>k&1:r,u=self.rows[k];v^=r;m^=u
        return v,m
    def add(self,v,m=0):
        v,m=self.reduce(v,m)
        if not v:return False
        k=v.bit_length()-1;self.rows[k]=(v,m)
        return True
    def __len__(self):return len(self.rows)
    def key(self):
        # Unique reduced-row form for the subspace, independent of coordinates.
        work={k:v for k,(v,m)in self.rows.items()}
        for k in sorted(work):
            for j in work:
                if j>k and work[j]>>k&1:work[j]^=work[k]
        return tuple(work[k]for k in sorted(work))

@dataclass(frozen=True)
class Certificate:
    input_bits:int
    gates:tuple
    outputs:tuple
    def to_dict(self):return asdict(self)
    @property
    def and_count(self):return len(self.gates)
    @property
    def clean_workspace(self):return len(self.gates)+2 if self.gates else 0
    @property
    def ccx_hmr_model(self):return len(self.gates)

def tables(cert):
    v=truth(cert.input_bits)
    for a,b in cert.gates:v.append(combine(v,a)&combine(v,b))
    return v,[combine(v,o) for o in cert.outputs]

def verify(cert,expected):
    """Independent scalar evaluator, not the table search implementation."""
    n=cert.input_bits;truth(n)
    if not expected or any(not isinstance(t,int) or t<0 or t.bit_length()>1<<n for t in expected):raise ValueError("target truth table")
    if len(cert.outputs)!=len(expected):return False
    for i in range(1<<n):
        vals=[1]+[(i>>k)&1 for k in range(n)]
        def v(mask):
            if not isinstance(mask,int) or mask<0 or mask.bit_length()>len(vals):raise ValueError("invalid mask")
            return sum(vals[k] for k in range(len(vals))if mask>>k&1)%2
        for a,b in cert.gates:vals.append(v(a)*v(b))
        if [v(o)for o in cert.outputs]!=[(t>>i)&1 for t in expected]:return False
    return True

def output_certificate(n,signals,gates,targets):
    b=Basis(signals);outs=[]
    for t in targets:
        r,m=b.reduce(t)
        if r:return None
        outs.append(m)
    cert=Certificate(n,tuple(gates),tuple(outs))
    if not verify(cert,targets):raise AssertionError("independent scalar verification")
    return cert

def anf_baseline(n,targets):
    """Common-subexpression ANF baseline; not a claim of optimal ANF synthesis."""
    v=truth(n);gates=[];known={0:1,**{1<<j:1<<(j+1)for j in range(n)}}
    def coeff(t):
        a=[(t>>i)&1 for i in range(1<<n)]
        for j in range(n):
            for i in range(1<<n):
                if i>>j&1:a[i]^=a[i^(1<<j)]
        return [i for i,x in enumerate(a)if x]
    def mon(m):
        if m not in known:
            low=m&-m
            a,b=mon(low),mon(m^low);gates.append((a,b));v.append(combine(v,a)&combine(v,b));known[m]=1<<(len(v)-1)
        return known[m]
    outs=[]
    for t in targets:
        mask=0
        for m in coeff(t):mask^=mon(m)
        outs.append(mask)
    c=Certificate(n,tuple(gates),tuple(outs))
    if not verify(c,targets):raise AssertionError("ANF verification")
    return c

def transformed(t,p):return sum(((t>>x)&1)<<i for i,x in enumerate(p))

def symmetry_generators(n,targets):
    """Discover admitted generators from translations, swaps and linear shears.
    The target span augmented with affine input coordinates must be invariant.
    This is an exact finite check, not an exhaustive automorphism search.
    """
    base=Basis(truth(n)+list(targets));gen=[]
    candidates=[]
    for i in range(n):
        candidates.append(("translate",i,i,tuple(x^(1<<i)for x in range(1<<n))))
        for j in range(n):
            if i==j:continue
            if i<j:candidates.append(("swap",i,j,tuple(x^((((x>>i)^(x>>j))&1)*((1<<i)|(1<<j)))for x in range(1<<n))))
            candidates.append(("shear",i,j,tuple(x^(((x>>i)&1)<<j)for x in range(1<<n))))
    for name,i,j,p in candidates:
        if len(set(p))!=(1<<n):raise AssertionError("not a permutation")
        if all(not base.reduce(transformed(t,p))[0]for t in targets):gen.append((name,i,j,p))
    return gen

def _parities(v):
    a=[0]*(1<<len(v))
    for m in range(1,len(a)):
        k=(m&-m).bit_length()-1;a[m]=a[m^(1<<k)]^v[k]
    return a
def _degree(n,t):
    a=[(t>>i)&1 for i in range(1<<n)]
    for j in range(n):
        for i in range(1<<n):
            if i>>j&1:a[i]^=a[i^(1<<j)]
    return max((i.bit_count()for i,c in enumerate(a)if c),default=0)

def linear_symmetry_group(n,targets):
    """Enumerate all GL(n,2) maps for n<=4, then test target-span invariance.
    No field multiplication, geometry label, or generating rule is supplied.
    The finite group is exact within the linear (not affine) search class.
    """
    if n>4:raise ValueError("full group search capped at four bits")
    E=Basis(truth(n)+list(targets));result=[];checked=0
    def recurse(cols):
        nonlocal checked
        if len(cols)==n:
            p=tuple(combine(cols,x)for x in range(1<<n));checked+=1
            if all(not E.reduce(transformed(t,p))[0]for t in targets):result.append(p)
            return
        B=Basis(cols)
        for v in range(1,1<<n):
            if B.reduce(v)[0]:recurse(cols+[v])
    recurse([])
    return result,checked

@lru_cache(maxsize=131072)
def degree(n,t):return _degree(n,t)

def discover(n,targets,*,beam=24,max_gates=6,rule="balanced",max_dimension=9,products_cap=2_000_000):
    """Geometry generator with an explicit bounded portfolio.

    Direct target coordinates advance the quotient rank; bridge coordinates
    offer alternative intermediate geometry. Semantic equivalence eliminates
    distinct expressions with the same span. Gate masks are independently
    checked on all inputs. Beam loss does not establish a lower bound.
    """
    if n>5 or max_dimension>10 or beam<1 or max_gates<0 or products_cap<1:raise ValueError("search bounds")
    if rule not in ("target","balanced","low_degree","orbit","group"):raise ValueError("rule")
    base=truth(n);T=list(targets)
    if not T or any(t<0 or t.bit_length()>1<<n for t in T):raise ValueError("target")
    direct=output_certificate(n,base,[],T)
    metrics=dict(rule=rule,products=0,distinct_extensions=0,states=0,duplicate_charts=0,refused=False,reason=None)
    if direct:return direct,metrics
    states=[(base,[],0)];seen={Basis(base).key()}
    sym=[g[3] for g in symmetry_generators(n,T)] if rule=="orbit" else []
    checks=0
    if rule=="group":sym,checks=linear_symmetry_group(n,T)
    metrics["symmetry_checks"]=checks
    metrics["symmetry_generators"]=len(sym);metrics["orbit_refusals"]=0
    # A finite set of verified automorphisms is enough for safe deduplication
    # when canonical keys agree; incomplete orbit coverage only loses pruning.
    orbit_seen=set()
    def orbitkey(V):
        b=Basis(V).key()
        return min([b]+[Basis([transformed(x,p)for x in V]).key()for p in sym])
    for depth in range(max_gates):
        new={};stop=False
        for signals,gates,_ in states:
            metrics["states"]+=1
            if len(signals)>=max_dimension:continue
            B=Basis(signals);E=Basis(signals+T);rows=_parities(signals);extensions={}
            # Complemented factors add an affine coordinate only; use masks
            # without constant bit for a representative of every factor class.
            for a in range(2,len(rows),2):
                if stop:break
                for b in range(a+2,len(rows),2):
                    metrics["products"]+=1
                    if metrics["products"]>products_cap:stop=True;break
                    q=rows[a]&rows[b];r,_=B.reduce(q)
                    if not r:continue
                    gain=not E.reduce(q)[0]
                    if rule=="target" and not gain:continue
                    key=(a.bit_count()+b.bit_count(),a,b)
                    prev=extensions.get(r)
                    if prev is None or key<prev[0]:extensions[r]=(key,q,gain,a,b)
            metrics["distinct_extensions"]+=len(extensions)
            for k,(_,q,gain,a,b) in extensions.items():
                V=signals+[q];G=gates+[(a,b)]
                b2=Basis(V);key=b2.key()
                if key in seen or key in new:metrics["duplicate_charts"]+=1;continue
                missing=len(Basis(V+T))-len(b2)
                if missing==0:
                    cert=output_certificate(n,V,G,T)
                    if cert is None:raise AssertionError("rank mismatch")
                    return cert,metrics
                # Bridge preference is based on low-degree factorizations
                # and the actual quotient rank, not fit on sampled data.
                d=degree(n,q)
                score=(missing,d if rule!="target" else 0,a.bit_count()+b.bit_count(),key) if rule!="low_degree" else (d,missing,a.bit_count()+b.bit_count(),key)
                new[key]=(score,V,G,missing)
            if stop:break
        ranked=[]
        for entry in sorted(new.values(),key=lambda x:x[0]):
            if rule in ("orbit","group"):
                key=orbitkey(entry[1])
                if key in orbit_seen:metrics["orbit_refusals"]+=1;continue
                orbit_seen.add(key)
            ranked.append(entry)
            if len(ranked)==beam:break
        states=[(V,G,m)for _,V,G,m in ranked];seen.update(Basis(V).key()for V,G,m in states)
        if stop or not states:break
    metrics.update(refused=True,reason="bounded search exhausted")
    return None,metrics
