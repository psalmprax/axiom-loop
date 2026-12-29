"""Independent finite rank-one quotient screen of the recovered fields.
For small GF64 enumerate every binary outer-product direction. For GF24
use the exact union of alternate minimum-rank interpolation charts and
semilinear orbits. This is a bounded support-space test, not a universal
bilinear-rank lower bound.
"""
import json,argparse,random,time
from pathlib import Path
from axiom_loop.geometry.charts import Basis
from axiom_loop.geometry.field_geometry import field_grid,modulus,plans,synthesize,interp_terms,verify_terms,discover_tensor,transport_terms
from axiom_geo_r52_refeed import symmetry_terms

def outer(a,b,n):
    x=0
    while a:
        i=(a&-a).bit_length()-1;a^=1<<i;x^=b<<(n*i)
    return x

def construct(T,rows):
    B=Basis();chosen=[]
    for a,b,v in rows:
        if B.add(v,1<<len(chosen)):chosen.append((a,b,v))
    weights=[0]*len(chosen)
    for j,t in enumerate(T):
        r,m=B.reduce(t)
        if r:return None
        while m:
            i=(m&-m).bit_length()-1;m^=1<<i;weights[i]^=1<<j
    return [(a,b,w)for (a,b,_),w in zip(chosen,weights)if w]

def screen(n,seed,cap):
    r=random.Random(seed);p=modulus(n);g=field_grid(p);D=discover_tensor(g);c=D['certificate'];base=D['terms']
    supports=[('base',base)]
    for rank,d,arr in plans(n):
        if rank==D['rank']and d:
            supports.append((f'place-plan-{d}',transport_terms(c,interp_terms(c['modulus'],d,arr))))
    if n==24:
        for i in range(12):
            pts=r.sample(list(range(16))+[None],11)
            supports.append((f'rational-{i}',transport_terms(c,interp_terms(c['modulus'],4,((1,11),),rational_points=pts))))
    for i in range(24 if n==24 else 6):
        supports.append((f'frobenius-{i}',symmetry_terms(base,c,1,1,i)))
    for i in range(12 if n==24 else 6):
        supports.append((f'scalar-{i}',symmetry_terms(base,c,r.randrange(1,1<<n),r.randrange(1,1<<n),r.randrange(n))))
    assert all(verify_terms(g,ts)for _,ts in supports)
    pool={}
    if n<=6:
        pool={outer(a,b,n):(a,b)for a in range(1,1<<n)for b in range(1,1<<n)}
    else:
        for _,ts in supports:
            for a,b,_ in ts:pool[outer(a,b,n)]=(a,b)
    T=[sum(((g[i][j]>>h)&1)<<(n*i+j)for i in range(n)for j in range(n))for h in range(n)]
    E=Basis(T);records=[];best=base
    for label,ts in supports:
        B=Basis(outer(a,b,n)for a,b,_ in ts)
        rows=[(a,b,v)for v,(a,b)in pool.items()if not B.reduce(v)[0]]
        residual=[E.reduce(v)[0]for a,b,v in rows]
        # A witness-bearing quotient basis is required for hyperplane tests.
        Q=Basis()
        for z in residual:Q.add(z,1<<len(Q))
        masks=[Q.reduce(z)[1]for z in residual];dim=len(Q)
        all_h=(1<<dim)-1
        hs=list(range(1,all_h+1))if all_h<=cap else [1<<i for i in range(dim)]+[r.randrange(1,1<<dim)for _ in range(max(0,cap-dim))]
        candidate=construct(T,rows);assert candidate is not None
        for h in hs:
            kept=[row for row,m in zip(rows,masks)if not(h&m).bit_count()%2]
            if len(kept)<n:continue
            a=construct(T,kept)
            if a is not None and len(a)<len(candidate):candidate=a
        assert verify_terms(g,candidate)
        if len(candidate)<len(best):best=candidate
        records.append(dict(label=label,span=len(B),rank_one_in_span=len(rows),quotient=dim,hyperplanes=len(hs),rank=len(candidate)))
    return dict(n=n,source_rank=D['rank'],best_rank=len(best),pool_directions=len(pool),support_count=len(records),records=records,terms=best,scope='exhaustive binary rank-one pool for n<=6; bounded union and quotient hyperplanes otherwise')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--seed',type=int,default=537799);p.add_argument('--cap',type=int,default=512);a=p.parse_args()
    res=[screen(n,a.seed+n,a.cap)for n in (6,24)];Path(a.output).write_text(json.dumps(res,indent=2)+'\n');print([{k:v for k,v in x.items()if k not in('records','terms')}for x in res])
