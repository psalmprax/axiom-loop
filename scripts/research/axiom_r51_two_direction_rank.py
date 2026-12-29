"""Exhaustive two-direction symmetric escape of a seven-GF8 tensor frame.
All 4095 rank-one symmetric directions are classified modulo incumbent span.
Each nonzero quotient is a singleton. A two-dimensional extension can only
add a three-direction circuit. Its three output weights must coincide.
For each circuit, optimize all seven internal rank-one dependencies exactly;
nonzero coefficient changes can only create equalities at cross-group XORs.
This proves the optimum within the stated two-new-direction class, not the
unrestricted tensor rank of GF4096 multiplication.
"""
from collections import Counter,defaultdict
import argparse,json,time
from pathlib import Path
from axiom_r51_rank_escape import outer,solve_basis,reduce_coord,verify

def main():
 p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('out',type=Path);p.add_argument('--triples',type=Path);o=p.parse_args();start=time.monotonic()
 inc=[tuple(r)for r in json.loads(o.baseline.read_text())];assert len(inc)==42 and all(a==b for a,b,w in inc) and verify(inc)
 atoms=[r[0]for r in inc];weights=[r[2]for r in inc];basis=solve_basis([outer(a)for a in atoms]);assert len(basis)==42
 core=[];quot={}
 for a in range(1,4096):
  c,m=reduce_coord(outer(a),basis)
  if c:assert c not in quot;quot[c]=(a,m)
  else:core.append((a,m))
 extras=[(a,m)for a,m in core if m.bit_count()!=1];assert len(extras)==7 and all(m.bit_count()==6 for a,m in extras)
 groups=[];union=0
 for a,m in extras:
  assert not union&m;union|=m;ids=[i for i in range(42)if m>>i&1]
  groups.append(([atoms[i]for i in ids]+[a],ids+[None],[weights[i]for i in ids]+[0]))
 assert union==(1<<42)-1
 q=sorted(quot);triples=[];stats=Counter();best=inc;checks=0;best_detail=None
 for i,r in enumerate(q):
  for s in q[i+1:]:
   z=r^s
   if z>s and z in quot:
    a,m=quot[r];b,n=quot[s];c,k=quot[z];triples.append((a,b,c,m^n^k))
 for a,b,c,m in triples:
  # For w not in this set, no cross-class pair becomes equal; each class
  # retains its old equalities, hence best possible count equals or exceeds w=0.
  allowed={0}
  for _,ids,ws in groups:
   for i,x in enumerate(ids):
    xi=x is not None and bool(m>>x&1)
    for j in range(i):
     y=ids[j];yj=y is not None and bool(m>>y&1)
     if xi!=yj:allowed.add(ws[i]^ws[j])
  local=42
  for w in allowed:
   checks+=1;out=[]
   if w:out.extend((x,x,w)for x in (a,b,c))
   for masks,ids,ws in groups:
    values=[v^(w if x is not None and m>>x&1 else 0)for v,x in zip(ws,ids)]
    k,_=Counter(values).most_common(1)[0]
    out.extend((x,x,v^k)for x,v in zip(masks,values)if v!=k)
   local=min(local,len(out))
   if len(out)<len(best):
    assert verify(out);best=out;best_detail=dict(triple=[a,b,c],coordinate=m,weight=w);print('improved',len(out),best_detail,flush=True)
  stats[local]+=1
 assert verify(best)
 receipt=dict(baseline_rank=42,span_rank=42,core_rank_one=len(core),outside_singleton_cosets=len(quot),exact_two_direction_circuits=len(triples),coefficient_candidates_checked=checks,minimum_per_span_histogram=dict(stats),best_rank=len(best),best_terms=best,best_detail=best_detail,exact_144_basis=True,seconds=time.monotonic()-start,scope='exhaustive symmetric rank-one extensions by at most two quotient dimensions; not global rank')
 o.out.write_text(json.dumps(receipt,indent=2)+'\n');print({k:v for k,v in receipt.items()if k!='best_terms'})
 if o.triples:o.triples.write_text(json.dumps(triples)+'\n')
if __name__=='__main__':main()
