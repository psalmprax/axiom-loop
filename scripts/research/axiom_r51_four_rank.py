"""Optimize each enumerated exact four-element quotient dependency.
This tests one shared nonzero output coefficient on the four new symmetric
terms, and all seven old local dependency shifts. Other coupled multi-cycle
coefficients are not covered by this screen.
"""
from collections import Counter
from pathlib import Path
import argparse,json,time
from axiom_r51_rank_escape import outer,solve_basis,reduce_coord,verify

def main():
 p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('quotient',type=Path);p.add_argument('circuits',type=Path);p.add_argument('out',type=Path);o=p.parse_args();start=time.monotonic()
 inc=[tuple(r)for r in json.loads(o.baseline.read_text())];atoms=[r[0]for r in inc];weights=[r[2]for r in inc];basis=solve_basis([outer(a)for a in atoms]);groups=[]
 for a in range(1,4096):
  c,m=reduce_coord(outer(a),basis)
  if c==0 and m.bit_count()==6:
   ids=[i for i in range(42)if m>>i&1];groups.append(([atoms[i]for i in ids]+[a],ids+[None],[weights[i]for i in ids]+[0]))
 assert len(groups)==7
 rows=json.loads(o.quotient.read_text());masks={};count=0
 for line in o.circuits.read_text().splitlines():
  i,j,k,l=map(int,line.split());a,b,c,d=[rows[t]for t in (i,j,k,l)];assert a[1]^b[1]^c[1]^d[1]==0;g=a[2]^b[2]^c[2]^d[2];masks.setdefault(g,[a[0],b[0],c[0],d[0]]);count+=1
 print('circuits',count,'unique coordinate masks',len(masks),flush=True)
 best=inc;checks=0;hist=Counter();detail=None
 for g,quad in masks.items():
  allowed={0}
  for _,ids,ws in groups:
   for i,x in enumerate(ids):
    xi=x is not None and bool(g>>x&1)
    for j in range(i):
     y=ids[j];yj=y is not None and bool(g>>y&1)
     if xi!=yj:allowed.add(ws[i]^ws[j])
  local=42
  for w in allowed:
   checks+=1;out=[(x,x,w)for x in quad]if w else []
   for masks_,ids,ws in groups:
    vals=[v^(w if x is not None and g>>x&1 else 0)for v,x in zip(ws,ids)];k,_=Counter(vals).most_common(1)[0];out.extend((a,a,v^k)for a,v in zip(masks_,vals)if v!=k)
   local=min(local,len(out))
   if len(out)<len(best):assert verify(out);best=out;detail=dict(masks=quad,weight=w,coordinate=g);print('improved',len(best),detail,flush=True)
  hist[local]+=1
 assert verify(best);r=dict(circuits=count,unique_coordinates=len(masks),coefficient_candidates=checks,rank_histogram=dict(hist),best_rank=len(best),best_terms=best,detail=detail,exact_144_basis=True,seconds=time.monotonic()-start,scope='single four-direction dependency with seven independent original local shifts')
 o.out.write_text(json.dumps(r,indent=2)+'\n');print({k:v for k,v in r.items()if k!='best_terms'})
if __name__=='__main__':main()
