"""Finite exact-rate geometry search, independent data errors and ideal syndrome."""
from pathlib import Path
import math,json
from fractions import Fraction
P=Path(__file__).parent
SCALE=10**60;NLOG=10_000_000;TARGET=Fraction(1,2000);MAX_BLOCK=10_000_000;MAX_LAYERS=6
def ceildiv(a,b):return (a+b-1)//b
def scaled_tail(n,t,p,first=False):
 # p is exact scaled upper. Use exact binomial tail for initial small
 # physical blocks, and rigorous factorial-moment union bound otherwise.
 if first and n<=128:
  f=Fraction(p,SCALE);q=sum(Fraction(math.comb(n,w))*f**w*(1-f)**(n-w)for w in range(t+1,n+1))
  return ceildiv(q.numerator*SCALE,q.denominator)
 return min(SCALE,ceildiv(math.comb(n,t+1)*p**(t+1),SCALE**t))
def run(mode='data_only'):
 codes=[dict(name='H'+str(m),n=(1<<m)-1,k=(1<<m)-1-2*m,tx=1,tz=1,m=m)for m in range(3,14)]
 codes.append(dict(name='GTC-k16',n=64,k=16,tx=4,tz=3))
 # Include actual GTC high-rate variants; equivalent n/k/radius dominated
 # by k16, so no fake duplicate search. BB72 radius2 and lower rate dominated.
 physical_p=Fraction(1,1000) if mode=='data_only'else (1-Fraction(998,1000)**14)/2
 initial=ceildiv(physical_p.numerator*SCALE,physical_p.denominator);count=0;feasible=0;pruned=0;best=None;leaders=[]
 def visit(seq,n,k,qx,qz):
  nonlocal count,feasible,pruned,best
  if seq:
   count+=1;blocks=ceildiv(NLOG,k);joint=min(SCALE,blocks*(qx+qz));data=n*blocks;anc=(n-k)*blocks;cost=(data+anc,data,joint,tuple(x['name']for x in seq))
   if joint*TARGET.denominator<=SCALE*TARGET.numerator:
    feasible+=1;r=dict(sequence=[x['name']for x in seq],block_data=n,block_logical=k,blocks=blocks,data=data,independent_stabilizer_ancillas=anc,total=data+anc,joint_error_upper_scaled=joint,axis_upper_scaled=[qx,qz],distance_lower=[math.prod(2*x['tx']+1 for x in seq),math.prod(2*x['tz']+1 for x in seq)])
    leaders.append((cost,r));leaders.sort(key=lambda x:x[0]);del leaders[12:]
    if best is None or cost<best[0]:best=cost,r
  if len(seq)==MAX_LAYERS:return
  for c in codes:
   if n*c['n']>MAX_BLOCK:pruned+=1;continue
   visit(seq+[c],n*c['n'],k*c['k'],scaled_tail(c['n'],c['tx'],qx,not seq),scaled_tail(c['n'],c['tz'],qz,not seq))
 visit([],1,1,initial,initial)
 out=dict(passed=best is not None,mode=mode,physical_probability=str(physical_p),scale=SCALE,logical_target=NLOG,joint_target=str(TARGET),actual_sequences_tested=count,actual_feasible=feasible,block_cap_pruned_edges=pruned,max_layers=MAX_LAYERS,block_data_cap=MAX_BLOCK,codes=codes,selected=best[1]if best else None,top=[x[1]for x in leaders],scope=('All ordered sequences length<=6 with listed code types/per-block data<=10M; rounded upward exact rational tails; one interval independent data errors, perfect syndrome/reset/EC arithmetic; no noisy readout/gates claim.' if mode=='data_only'else 'Same finite sequence domain; 13 independent data-fault rounds plus one independent destructive final data-bit readout, accumulated parity; ideal stabilizer extraction/reset and no correction using noisy intermediate syndromes; separate 13-round horizon, not distance-round/MWPM incumbent admission.'))
 (P/('search.json'if mode=='data_only'else 'search-14.json')).write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out['selected'],indent=2));print(count,feasible,pruned)
 return out
if __name__=='__main__':run();run('14_accumulated')
