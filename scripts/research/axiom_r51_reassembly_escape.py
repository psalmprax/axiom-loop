"""Exact bounded two-residual reassembly search for the GF64 inverse.
Candidate products have one of three linear nonzero GF4 norm factors and an
arbitrary linear combination of the 14 scaffold source/quadratic signals.
All 49,149 products are enumerated as 64-bit truth tables. For a rank-six
inverse quotient, a two-dimensional residual span needs at least eight
independent product directions to carry all six outputs. Consequently it
must contain at least two residual classes with multiple candidate values.
The search exhausts those pairs and certifies every admitted output truth table.
"""
from collections import defaultdict,Counter
from pathlib import Path
import argparse,json,time
from axiom_r51_reassembly import combine,tt,power
from axiom_r51_rank_escape import solve_basis,reduce_coord

def main():
 p=argparse.ArgumentParser();p.add_argument('scaffold',type=Path);p.add_argument('out',type=Path);o=p.parse_args();start=time.monotonic();x=json.loads(o.scaffold.read_text())
 inp=[tt(lambda x,j=j:x>>j&1)for j in range(6)];one=(1<<64)-1
 q=[combine(inp,u)&combine(inp,v)for u,v in x['quadratics']];sig=inp+q;known=[one]+sig;ns=[combine(inp,u)&combine(known,v)for u,v in x['norm_gates']];nor=[combine(known+ns,m)for m in x['norm_outputs']];base=[one]+sig+nor;S=solve_basis(base);T=[tt(lambda v,j=j:power(v,62,x['modulus'])>>j&1)for j in range(6)];B=solve_basis(base+T);assert len(B)-len(S)==6
 res=defaultdict(dict);tested=0
 for t in (1,2,3):
  nr=combine(nor,t)
  for m in range(1,1<<14):
   z=combine(sig,m)&nr;q,_=reduce_coord(z,S);r,_=reduce_coord(z,B);tested+=1
   if q:
    prev=res[r].get(q)
    if prev is None or (m.bit_count()+t.bit_count(),m,t)<(prev[0].bit_count()+prev[1].bit_count(),prev[0],prev[1]):res[r][q]=(m,t,z)
 assert not res[0]
 sizes=Counter(len(v)for k,v in res.items()if k);multi=sorted(k for k,v in res.items()if len(v)>1);max_class=max(sizes)
 assert max_class<=3
 seen=set();best=None;rankhist=Counter();spans=0
 for i,r in enumerate(multi):
  for s in multi[i+1:]:
   sp=tuple(sorted((r,s,r^s)))
   if sp in seen:continue
   seen.add(sp);cs=[v for u in sp for v in res.get(u,{}).values()]
   if len(cs)<8:continue
   spans+=1;selected=[];E=dict(S)
   for v in sorted(cs,key=lambda v:(v[0].bit_count()+v[1].bit_count(),v[0],v[1])):
    z,_=reduce_coord(v[2],E)
    if z:E[z.bit_length()-1]=(z,0);selected.append(v)
   rankhist[len(selected)]+=1
   if len(selected)>8 or any(reduce_coord(v,E)[0]for v in T):continue
   P=solve_basis(base+[z for l,r,z in selected]);output_masks=[reduce_coord(v,P)[1]for v in T];assert all(combine(base+[z for l,r,z in selected],m)==v for m,v in zip(output_masks,T))
   best=dict(residual_basis=[r,s],products=[(l,r)for l,r,z in selected],output_masks=output_masks,all_64_exact=True,gate_count=len(selected));break
  if best:break
 r=dict(tested_products=tested,product_residual_classes=len(res)-1,class_cardinalities=dict(sizes),multi_classes=len(multi),spans_passed_cardinality=spans,rank_histogram=dict(rankhist),visited_spans=len(seen),best=best,baseline_reassembly_gates=9,seconds=time.monotonic()-start,scope='one-norm-factor products with fixed scaffold; ≤2 additional quotient directions')
 o.out.write_text(json.dumps(r,indent=2)+'\n');print(r)
if __name__=='__main__':main()
