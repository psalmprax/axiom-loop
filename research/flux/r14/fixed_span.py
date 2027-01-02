"""Exact Veronese intersection and rank obstruction for pinned public GF4096 chart.
The proof is restricted to fixed symmetric rank-one span, not general rank.
"""
import json
from pathlib import Path
from symmetric import *
def main():
 p=Path(__file__).parent
 terms=tuple(tuple(t) for t in json.loads((p/'source-field42.json').read_text()))
 assert verify_tensor(12,terms,0x1053) and all(a==b for a,b,c in terms)
 piv={}
 for i,(a,b,c) in enumerate(terms):
  v,k=eliminate(vector(12,a),piv)
  assert v;piv[v.bit_length()-1]=v,k^(1<<i)
 inside=[];new=[];existing={a for a,b,c in terms}
 for a in range(1,1<<12):
  v,k=eliminate(vector(12,a),piv)
  if not v:
   inside.append(a)
   if a not in existing:new.append((a,k))
 # Independent null relations, disjoint supports, exhaust nullity.
 assert len(piv)==42 and len(inside)==49 and len(new)==7
 assert all(not(k&l)for i,(_,k) in enumerate(new)for _,l in new[:i]) and sum(k.bit_count()for a,k in new)==42
 groups=[];best=[]
 for a,k in new:
  assert k.bit_count()==6
  members=[(terms[j][0],terms[j][2]) for j in bits(k)]+[(a,0)]
  # Verify null relation directly, not just through rank reduction.
  v=0
  for m,c in members:v^=vector(12,m)
  assert v==0
  assert len({c for m,c in members})==7
  # Each coefficient assignment differs by adding same output vector
  # to the seven members; at most one zero. Exactly seven choices attain 6.
  choices=[]
  for _,shift in members:
   t=[(m,m,c^shift) for m,c in members if c^shift]
   assert len(t)==6
   choices.append(t)
  selected=min(choices,key=lambda ts:(sum(a.bit_count()+b.bit_count()+c.bit_count()-3 for a,b,c in ts),ts))
  best+=selected
  groups.append(dict(members=members,lower=6,choice_count=7))
 best=tuple(sorted(best));assert verify_tensor(12,best,0x1053)
 return dict(source_rank=42,enumerated=4095,rank_one_in_span=49,nullity=7,groups=groups,minimum_fixed_span_rank=42,rank_minimizers=7**7,source_weight=sum(a.bit_count()+b.bit_count()+c.bit_count()-3 for a,b,c in terms),min_weight=sum(a.bit_count()+b.bit_count()+c.bit_count()-3 for a,b,c in best),best=best)
if __name__=="__main__":print(json.dumps(main(),indent=2))
