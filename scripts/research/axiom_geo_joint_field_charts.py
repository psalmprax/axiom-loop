"""Joint GL2(GF8) reassembly charts on the full valid 64-input manifold."""
import json,argparse,itertools
from collections import Counter
from pathlib import Path
from axiom_loop.geometry.charts import truth,combine,Basis
from axiom_geo_norm_inverse import mul,inv,norm,target
def run():
    k=truth(6)+target();S=Basis(k)
    def mask(fun):
        return sum(int(fun(1<<j))<<(j+1)for j in range(6))
    # Nonzero GF8 row and nonzero scalar frame. The GL2 row pair must be
    # independent over GF8; left rescaling is already included in the row.
    charts=[]
    for a,b in itertools.product(range(8),repeat=2):
        if not(a or b):continue
        for c in range(1,8):
            fs=[]
            for m in (1,2,4,3,5,6):
                l=mask(lambda x:((mul(a,x&7)^mul(b,x>>3))&m).bit_count()%2)
                r=sum(((mul(c,1<<i)&m).bit_count()%2)<<(7+i)for i in range(3))
                fs.append((l,r,S.reduce(combine(k,l)&combine(k,r))[0]))
            charts.append((a,b,c,fs))
    hist=Counter();best=None;tested=0
    T=[sum(((mul(x&7,inv(norm(x)))|(mul(x>>3,inv(norm(x)))<<3))>>j&1)<<x for x in range(64))for j in range(6)]
    for i,(a,b,c,fs) in enumerate(charts):
        for d,e,f,gs in charts[i+1:]:
            if mul(a,e)==mul(b,d):continue
            R=Basis([z for _,_,z in fs+gs]);rank=len(R);hist[rank]+=1;tested+=1
            if rank<12 and (best is None or rank<best['rank']):
                allg=fs+gs;chosen=[];B=Basis()
                for l,r,z in allg:
                    if B.add(z):chosen.append((l,r))
                V=k+[combine(k,l)&combine(k,r)for l,r in chosen];B=Basis(V);out=[]
                for t in T:
                    r,m=B.reduce(t);assert not r;out.append(m)
                best=dict(rank=rank,chart=[a,b,c,d,e,f],gates=chosen,outputs=out)
                print('found',best,flush=True)
    return dict(charts=len(charts),tested=tested,rank_hist=dict(hist),best=best)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args()
    d=run();a.out.write_text(json.dumps(d,indent=2)+'\n');print(d)
