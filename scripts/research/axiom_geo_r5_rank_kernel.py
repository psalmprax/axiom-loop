"""Re-feed the actual R4 rank support and discover rank-one quotient kernels.
For each chosen left parity, solve the exact linear right-factor kernel modulo
the actual retained product span. This covers all right directions for that
left parity when the kernel is within the stated bound. Not a global rank
lower bound or unrestricted nonlinear synthesis."""
import argparse,json,random,time
from pathlib import Path
from axiom_loop.geometry.frame_reentry import project_literal,recover_factors
from axiom_loop.geometry.rectangular_geometry import literal_bilinear_table
from axiom_loop.geometry.charts import Basis,combine
from axiom_loop.geometry.field_geometry import kernel,verify_terms
from axiom_loop.geometry.bilinear_native import bits
from axiom_geo_r52_binary_review import decode
from axiom_geo_r52_rank_refeed import outer,construct

def run(source,seed,left_cap=4096,right_cap=1024,hyperplanes=1024):
    n=24;r=random.Random(seed);single,_,_=project_literal(decode(source))
    terms,_=recover_factors(single);table=literal_bilinear_table(single,n,n,n)
    assert verify_terms(table,terms)
    original=[(a,b,outer(a,b,n))for a,b,w in terms];B=Basis(v for a,b,v in original)
    T=[sum(((table[i][j]>>h)&1)<<(n*i+j)for i in range(n)for j in range(n))for h in range(n)]
    E=Basis(T);Q=[[B.reduce(1<<(n*i+j))[0]for j in range(n)]for i in range(n)]
    factors=sorted({a for a,b,w in terms});rr={v:(a,b,v)for a,b,v in original}
    candidates=list(dict.fromkeys(factors+[a^b for a in factors for b in factors if a!=b]))
    # Include complete original factor list, then pair directions in stable
    # order; random directions fill remaining budget.
    candidates=list(dict.fromkeys(candidates+[r.randrange(1,1<<n)for _ in range(left_cap)]))[:left_cap]
    kernel_count=0;complete=0;max_kernel=0;directions=0
    for a in candidates:
        cols=[0]*n
        for i in bits(a):cols=[x^y for x,y in zip(cols,Q[i])]
        K=kernel(cols);max_kernel=max(max_kernel,len(K))
        if not K:continue
        kernel_count+=1;masks=[0]
        if (1<<len(K))-1<=right_cap:
            for v in K:masks += [x^v for x in masks]
            complete+=1
        else:
            masks=K+[x^y for x in K for y in K if x!=y]
            masks=list(dict.fromkeys(masks))[:right_cap]
        for b in masks:
            if not b:continue
            directions+=1;v=outer(a,b,n)
            if B.reduce(v)[0]:raise AssertionError("invalid rank-one direction")
            rr[v]=(a,b,v)
    rows=list(rr.values());res=[E.reduce(v)[0]for a,b,v in rows];U=Basis()
    for z in res:U.add(z,1<<len(U))
    coordinates=[U.reduce(z)[1]for z in res];dim=len(U)
    hs=list(range(1,1<<dim))if (1<<dim)-1<=hyperplanes else [1<<i for i in range(dim)]+[r.randrange(1,1<<dim)for _ in range(max(0,hyperplanes-dim))]
    best=construct(T,rows);assert best is not None
    for h in hs:
        g=construct(T,[x for x,c in zip(rows,coordinates)if not(h&c).bit_count()%2])
        if g is not None and len(g)<len(best):best=g
    assert verify_terms(table,best)
    return dict(source_rank=len(terms),span_rank=len(B),output_rank=len(E),left_parities=len(candidates),right_kernel_nonzero=kernel_count,right_kernels_complete=complete,max_right_kernel_dim=max_kernel,rank_one_directions=len(rr),admitted_right_directions=directions,quotient_dim=dim,hyperplanes=len(hs),best_rank=len(best),terms=best,scope='actual literal R4 support, bounded left directions and quotient hyperplanes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--seed',type=int,default=538799);a=p.parse_args()
    res=run(a.source,a.seed);a.output.write_text(json.dumps(res,indent=2)+'\n');print({k:v for k,v in res.items()if k!='terms'})
