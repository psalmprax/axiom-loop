"""Exact rank-two alternating completion of the 8-bit joint polynomial map.
Linear parts of each AND are free XORs. The quotient is its polar form;
we minimize the number of decomposable alternating directions and restore
linear terms exactly. Every candidate checked on all 256 inputs.
"""
from pathlib import Path
import argparse,json,random,time,itertools
from collections import defaultdict,Counter
from axiom_r51_rank_escape import solve_basis,reduce_coord
from axiom_r51_reassembly import combine

def wedge(a,b,n=8):
 z=0;k=0
 for i in range(n):
  for j in range(i+1,n):z|=(((a>>i&1)&(b>>j&1))^((a>>j&1)&(b>>i&1)))<<k;k+=1
 return z

def eval_gate(a,b,x):return ((a&x).bit_count()&1)&((b&x).bit_count()&1)
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--rounds',type=int,default=300);p.add_argument('--trials',type=int,default=100);p.add_argument('--seed',type=int,default=51107);o=p.parse_args();start=time.monotonic();rng=random.Random(o.seed);src=json.loads(o.source.read_text());g=[tuple(x)for x in src['gates']];outs=src['outputs'];base=[wedge(a,b)for a,b in g];T=[combine(base,m)for _,m in outs]
 directions={}
 for a in range(1,256):
  for b in range(a+1,256):
   z=wedge(a,b)
   if z not in directions or a.bit_count()+b.bit_count()<sum(x.bit_count()for x in directions[z]):directions[z]=(a,b)
 assert len(directions)==10795
 def construct(fs):
  B=solve_basis(fs);masks=[];used=0
  for t in T:
   r,m=reduce_coord(t,B)
   if r:return None
   masks.append(m);used|=m
  fs=[v for j,v in enumerate(fs)if used>>j&1];B=solve_basis(fs);masks=[reduce_coord(t,B)[1]for t in T]
  return fs,masks
 def verify(fs,masks):
  gates=[directions[z]for z in fs];linear=[]
  for (old_l,old_m),m in zip(outs,masks):
   vals=[]
   for i in range(8):
    x=1<<i;v=(old_l&x).bit_count()&1
    for j,(a,b)in enumerate(g):
     if old_m>>j&1:v^=eval_gate(a,b,x)
    for j,(a,b)in enumerate(gates):
     if m>>j&1:v^=eval_gate(a,b,x)
    vals.append(v)
   linear.append(sum(v<<i for i,v in enumerate(vals)))
  for x in range(256):
   for (ol,om),l,m in zip(outs,linear,masks):
    left=(ol&x).bit_count()&1;right=(l&x).bit_count()&1
    for j,(a,b)in enumerate(g):
     if om>>j&1:left^=eval_gate(a,b,x)
    for j,(a,b)in enumerate(gates):
     if m>>j&1:right^=eval_gate(a,b,x)
    assert left==right
  return gates,list(zip(linear,masks))
 current,weights=construct(base);best=(current,weights);history=[];checks=0;initial=None
 for n in range(o.rounds):
  B=solve_basis(current);cosets=defaultdict(list)
  for d in directions:cosets[reduce_coord(d,B)[0]].append(d)
  core=cosets.pop(0);cands=sorted(cosets.values(),key=len,reverse=True)
  if initial is None:initial=dict(rank=len(B),core=len(core),coset_histogram=dict(Counter(map(len,cands))))
  if n==0:choices=cands[:min(60,len(cands))]
  else:choices=[rng.choice(cands[:min(50,len(cands))])]
  for extra in choices:
   for j in range(o.trials):
    support=core+extra; rng.shuffle(support);res=construct(support);checks+=1
    if res is None:continue
    fs,ws=res
    if len(fs)<len(best[0]):verify(fs,ws);best=(fs,ws);history.append(dict(round=n,rank=len(fs),core=len(core),extra=len(extra)));print('improved',history[-1],flush=True)
    if len(fs)<=len(current):current=fs
  if n%25==0:print('round',n,'core',len(core),'best',len(best[0]),flush=True)
 gates,outputs=verify(*best);report=dict(baseline=len(g),initial=initial,checks=checks,best_rank=len(gates),gates=gates,outputs=outputs,history=history,all_256_exact=True,seconds=time.monotonic()-start,scope='one-direction polar span expansions with bounded basis search')
 o.out.write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items()if k not in ('gates','outputs')})
if __name__=='__main__':main()
