"""Find smaller decomposable-product coordinate spans for quadratic maps.

Boolean quadratic terms are represented by alternating polar forms. Diagonal
terms are intentionally excluded: a caller must independently restore the
resulting affine correction. In a fixed product span, enumerate decomposable
directions via exact right kernels and search hyperplanes containing the
entire target space. Every admitted support is checked coefficient by
coefficient; budgets only affect completeness, not exactness.
"""
from itertools import combinations
from random import Random
from .charts import Basis,combine

def wedge(n,a,b):
    # packed upper triangle, no diagonal; a wedge b is a GF2 alternating form
    z=0;k=0
    for i in range(n):
        for j in range(i+1,n):
            z|=(((a>>i)&1)*((b>>j)&1)^((a>>j)&1)*((b>>i)&1))<<k;k+=1
    return z

def _basis_with_coeff(items):
    B=Basis()
    for i,v in enumerate(items):B.add(v,1<<i)
    return B
def _targets(n,terms,nout):
    T=[0]*nout
    for a,b,w,*_ in terms:
        p=wedge(n,a,b)
        while w:
            j=(w&-w).bit_length()-1;w^=1<<j;T[j]^=p
    return T
def verify_polar(n,old,new,nout):
    return _targets(n,old,nout)==_targets(n,new,nout)

def _construct(n,T,candidates):
    B=Basis();chosen=[]
    for a,b,v in candidates:
        r,_=B.reduce(v)
        if r:
            B.add(v,1<<len(chosen));chosen.append((a,b,v))
    weights=[0]*len(chosen)
    for j,t in enumerate(T):
        r,m=B.reduce(t)
        if r:return None
        while m:
            k=(m&-m).bit_length()-1;m^=1<<k;weights[k]|=1<<j
    return [(a,b,w)for (a,b,_),w in zip(chosen,weights)if w]

def census(n,terms,*,left_cap=3000,kernel_cap=256,seed=532):
    # Original independent product coordinate basis.
    P=[];B=Basis()
    for a,b,*_ in terms:
        w=wedge(n,a,b)
        if B.add(w,1<<len(P)):P.append((a,b,w))
    R=len(P);rows=[p[2]for p in P]
    # Precompute exact quotient/coordinate of all elementary wedges.
    q=[[0]*n for _ in range(n)];c=[[0]*n for _ in range(n)];k=0
    for i in range(n):
        for j in range(i+1,n):
            v,m=B.reduce(1<<k);k+=1;q[i][j]=q[j][i]=v;c[i][j]=c[j][i]=m
    factors=sorted({a for t in terms for a in t[:2]if a})
    left=list(dict.fromkeys(factors+[a^b for a,b in combinations(factors,2)if a!=b]))
    exhaustive=(1<<n)-1<=left_cap
    if exhaustive:left=list(range(1,1<<n))
    else:
        rng=Random(seed);extra=[rng.randrange(1,1<<n)for _ in range(left_cap)]
        left=list(dict.fromkeys(left+extra))[:left_cap]
    found={v:(a,b,v)for a,b,v in P};probes=0;kernel_dirs=0
    for a in left:
        probes+=1;Q=[0]*n;C=[0]*n;m=a
        while m:
            i=(m&-m).bit_length()-1;m^=1<<i
            Q=[x^y for x,y in zip(Q,q[i])];C=[x^y for x,y in zip(C,c[i])]
        piv={};dep=[]
        for j,x in enumerate(Q):
            u=1<<j
            while x:
                k=x.bit_length()-1
                if k not in piv:piv[k]=(x,u);break
                y,t=piv[k];x^=y;u^=t
            if not x:dep.append(u)
        kernel_dirs+=len(dep)
        if (1<<len(dep))-1<=kernel_cap:
            masks=[0]
            for u in dep:masks += [x^u for x in masks]
            masks=masks[1:]
        else:
            masks=dep+[a^b for a,b in combinations(dep,2)]
            masks=masks[:kernel_cap]
        for b in masks:
            coord=combine(C,b)
            if not coord:continue
            w=combine(rows,coord)
            # Direct independent equality on each admitted factor pair.
            if w not in found:
                if wedge(n,a,b)!=w:raise AssertionError("decomposable kernel")
                found[w]=(a,b,w)
    return list(found.values()),dict(original_polar_rank=R,left_trials=probes,exhaustive_left=exhaustive,kernel_directions=kernel_dirs,rank_one=len(found))

def compress(n,terms,nout,*,left_cap=3000,hyperplane_cap=2048,seed=532):
    T=_targets(n,terms,nout);old=len(terms);initial=[(a,b,wedge(n,a,b))for a,b,*_ in terms]
    best=_construct(n,T,initial)
    if best is None:raise AssertionError("original product span")
    candidates,m=census(n,terms,left_cap=left_cap,seed=seed)
    full=_construct(n,T,candidates)
    if full and len(full)<len(best):best=full
    # Residual coordinates of the product span modulo the target subspace.
    E=Basis(T);Q=Basis()
    residual=[]
    for a,b,v in candidates:
        z,_=E.reduce(v)
        if z:Q.add(z,1<<len(Q))
        residual.append(z)
    residual_masks=[Q.reduce(z)[1]for z in residual]
    d=len(Q);m['quotient_dim']=d
    all_masks=(1<<d)-1
    if all_masks<=hyperplane_cap:hs=list(range(1,all_masks+1));exhaustive=True
    else:
        rng=Random(seed+1)
        hs=[1<<i for i in range(d)]+[(1<<i)|(1<<j)for i,j in combinations(range(d),2)]
        hs=list(dict.fromkeys(hs+[rng.randrange(1,1<<d)for _ in range(hyperplane_cap)]))[:hyperplane_cap];exhaustive=False
    m['hyperplanes_tested']=0;m['hyperplanes_exhaustive']=exhaustive
    # One hyperplane reduction, followed by direct elimination.
    for h in hs:
        m['hyperplanes_tested']+=1
        cs=[t for t,r in zip(candidates,residual_masks)if not(h&r).bit_count()%2]
        if len(cs)<len(Basis(T)):continue
        z=_construct(n,T,cs)
        if z is not None and len(z)<len(best):best=z
        if len(best)==len(Basis(T)):break
    if not verify_polar(n,terms,best,nout):raise AssertionError("polar mismatch")
    m.update(baseline=old,rank=len(best),verified_polar=True)
    return best,m
