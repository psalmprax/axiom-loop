"""One-new-direction geometry escape for an existing independent
decomposable polar support. Outside rank-one factors sharing a quotient
coset create new coordinate differences within the incumbent span.
Search product omissions by exact restriction of target coefficient space.
"""
from itertools import combinations
from random import Random
from collections import defaultdict
from .charts import Basis
from .polar_geometry import wedge,_targets,_construct,verify_polar

def escape(n,terms,nout,*,pair_cap=180000,subset_cap=5,candidate_cap=250000,seed=532):
    P=[(a,b,wedge(n,a,b))for a,b,w,*_ in terms];B=Basis([z for a,b,z in P]);R=len(P)
    if len(B)!=R:return None,dict(reason="dependent original support; use direct compressor")
    T=_targets(n,terms,nout);tc=[]
    for t in T:
        r,m=B.reduce(t)
        if r:raise AssertionError("target not in incumbent span")
        tc.append(m)
    rng=Random(seed);f=sorted({a for t in terms for a in t[:2]if a})
    if n<=8:
        f=list(range(1,1<<n));exhaustive=True
    else:
        f=list(dict.fromkeys(f+[a^b for a,b in combinations(f,2)if a!=b]))
        # Keep candidate pool bounded by explicit number of factor pairs.
        if len(f)*(len(f)-1)//2>pair_cap:f=f[:int((2*pair_cap)**.5)]
        exhaustive=False
    classes={};probes=0;outside=0
    for a,b in combinations(f,2):
        probes+=1
        if probes>pair_cap:break
        z=wedge(n,a,b);q,m=B.reduce(z)
        if not q:continue
        outside+=1;rows=classes.setdefault(q,{})
        rows.setdefault(m,(a,b,z))
    multi=[(q,c)for q,c in classes.items()if len(c)>1]
    tested=0;largest=max((len(v)for q,v in multi),default=0);best=None
    for q,C in sorted(multi,key=lambda v:-len(v[1])):
        items=list(C.items())
        for size in range(2,min(subset_cap,len(items))+1):
            for selected in combinations(items,size):
                m0=selected[0][0];ds=[m^m0 for m,z in selected[1:]]
                active=0
                for d in ds:active|=d
                ids=[i for i in range(R)if active>>i&1]
                for omitted in combinations(ids,size+1):
                    tested+=1
                    if tested>candidate_cap:break
                    mask=sum(1<<i for i in omitted)
                    K=Basis([d&mask for d in ds])
                    if any(K.reduce(t&mask)[0]for t in tc):continue
                    rows=[x for i,x in enumerate(P)if not mask>>i&1]+[z for m,z in selected]
                    c=_construct(n,T,rows)
                    if c is None or len(c)>=R:continue
                    if not verify_polar(n,terms,c,nout):raise AssertionError("escape")
                    best=c;break
                if best or tested>candidate_cap:break
            if best or tested>candidate_cap:break
        if best or tested>candidate_cap:break
    return best,dict(n=n,nout=nout,baseline=R,proposed_rank=len(best)if best else R,lefts=len(f),pair_trials=probes,exhaustive_all_factor_pairs=exhaustive and probes<=pair_cap,quotient_classes=len(classes),multi_classes=len(multi),largest_class=largest,restriction_trials=tested,subset_cap=subset_cap,candidate_cap=candidate_cap)
