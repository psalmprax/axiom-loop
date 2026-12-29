"""One-new-quotient rank escape from the *literal R4* multiplication support.
Alternative rank-one directions are taken from independently verified exact
field charts. A pair with equal nonzero external quotient provides a possible
rank escape. Search their enlarged supports; never infer rank from samples.
"""
import argparse,json,random
from collections import defaultdict
from pathlib import Path
from axiom_loop.geometry.frame_reentry import project_literal,recover_factors
from axiom_loop.geometry.rectangular_geometry import literal_bilinear_table
from axiom_loop.geometry.charts import Basis
from axiom_loop.geometry.field_geometry import discover_tensor,plans,interp_terms,transport_terms,verify_terms
from axiom_geo_r52_refeed import symmetry_terms
from axiom_geo_r52_binary_review import decode
from axiom_geo_r52_rank_refeed import outer,construct

def run(source,seed):
    n=24;r=random.Random(seed);single,_,_=project_literal(decode(source))
    old,_=recover_factors(single);table=literal_bilinear_table(single,n,n,n);D=discover_tensor(table);c=D['certificate']
    original=[(a,b,outer(a,b,n))for a,b,w in old];B=Basis(v for a,b,v in original)
    T=[sum(((table[i][j]>>h)&1)<<(n*i+j)for i in range(n)for j in range(n))for h in range(n)]
    E=Basis(T);pool={v:(a,b,v)for a,b,v in original};charts=0
    def add(ts):
        nonlocal charts
        assert verify_terms(table,ts);charts+=1
        for a,b,w in ts:
            v=outer(a,b,n);pool[v]=(a,b,v)
    for bound,d,arr in plans(n):
        if bound==99 and d:add(transport_terms(c,interp_terms(c['modulus'],d,arr)))
    for i in range(24):add(symmetry_terms(old,c,1,1,i))
    for i in range(24):add(symmetry_terms(old,c,r.randrange(1,1<<n),r.randrange(1,1<<n),r.randrange(n)))
    for i in range(16):
        pts=r.sample(list(range(16))+[None],11)
        add(transport_terms(c,interp_terms(c['modulus'],4,((1,11),),rational_points=pts)))
    groups=defaultdict(list);inside=[]
    for a,b,v in pool.values():
        q,_=B.reduce(v)
        if q:groups[q].append((a,b,v))
        else:inside.append((a,b,v))
    eligible=[x for x in groups.values()if len(x)>1];best=old;tests=0;rows_tested=0
    # In each one-dimensional external extension, compare complete target
    # coverage after a bounded set of quotient hyperplanes and basis orders.
    for extra in eligible:
        rows=extra+inside;Q=Basis();res=[E.reduce(v)[0]for a,b,v in rows]
        for z in res:Q.add(z,1<<len(Q))
        masks=[Q.reduce(z)[1]for z in res];dim=len(Q)
        hs=[1<<i for i in range(dim)]+[r.randrange(1,1<<dim)for _ in range(32)]
        for h in hs:
            kept=[x for x,m in zip(rows,masks)if not(h&m).bit_count()%2]
            ts=construct(T,kept);tests+=1
            if ts is not None:
                rows_tested+=1
                assert verify_terms(table,ts)
                if len(ts)<len(best):best=ts
    return dict(charts=charts,pool=len(pool),inside=len(inside),external_quotients=len(groups),collision_groups=len(eligible),collision_directions=sum(map(len,eligible)),hyperplanes=tests,feasible=rows_tested,best_rank=len(best),source_rank=len(old),terms=best,scope='one-new-quotient test, bounded chart union, not global rank lower bound')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--seed',type=int,default=539000);a=p.parse_args()
    res=run(a.source,a.seed);a.output.write_text(json.dumps(res,indent=2)+'\n');print({k:v for k,v in res.items()if k!='terms'})
