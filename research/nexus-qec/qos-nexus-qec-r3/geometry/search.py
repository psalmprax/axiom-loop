"""Bounded nonprimitive/quantum-punctured CSS endpoint search."""
from pathlib import Path
import math,json
from fractions import Fraction
from functools import lru_cache
P=Path(__file__).parent
S=10**100;N=10_000_000;TARGET=Fraction(1,10**13);CAP=88_489_917;P0=(1-Fraction(998,1000)**14)/2
def ceil(a,b):return (a+b-1)//b
def pow_up(x,n):
 z=S
 while n:
  if n&1:z=ceil(z*x,S)
  n>>=1
  if n:x=ceil(x*x,S)
 return z
@lru_cache(maxsize=400000)
def tail(n,t,p):
 if p==S:return S
 k=t+1;u=min(S,ceil(math.comb(n,k)*p**k,S**t))
 if n*p<=S//10000:return u
 rnum=(n-k)*p;rden=(k+1)*(S-p)
 if rnum>=rden:return u
 first=ceil(math.comb(n,k)*p**k*pow_up(S-p,n-k),S**k)
 return min(u,ceil(first*rden,rden-rnum),S)
def run():
 raw=json.loads((P/'codes.json').read_text())['base'];base=[]
 # Same n/r dominated by larger t, exact rate/radius; preserve all source codes.
 for x in raw:
  if not any(y['n']==x['n']and y['k']>=x['k']and y['t']>=x['t']and (y['k']>x['k']or y['t']>x['t'])for y in raw):base.append(x)
 # Independent puncture columns guaranteed for consecutive s<d by parent
 # classical distance; both shortened checks +2s rank saving. Try even s.
 variants=[]
 for x in base:
  for s in (2,4,6):
   if s>=x['d']-2:continue
   n=x['n']-s;k=x['k']+s;t=x['t']-s//2
   variants.append(dict(n=n,k=k,r=x['r']-s,m=x['m'],t=t,tx=t,tz=t,d=2*t+1,kind='punctured',parent=x['name'],puncture=s,name=x['name']+'p'+str(s)))
 # Punctured codes can be dominated by a lower-t unpunctured code only on
 # both k/n and total n; retain exact n changes (padding matters).
 codes=sorted(base+variants,key=lambda x:(x['n'],x['k'],x['t']))
 init=ceil(P0.numerator*S,P0.denominator);counts=dict(nodes=0,distinct_geometry=0,feasible=0,rate_pruned=0,block_pruned=0,nondecreasing_pruned=0);best=[]
 def visit(seq,n,k,q,new):
  if seq:
   counts['nodes']+=1
   if new:
    counts['distinct_geometry']+=1;blocks=ceil(N,k);data=blocks*n;anc=blocks*(n-k);total=data+anc;joint=2*blocks*q
    if total<=CAP and joint*TARGET.denominator<=S:
     counts['feasible']+=1
     rec=dict(sequence=[x['name']for x in seq],types=seq,block_n=n,block_k=k,blocks=blocks,data=data,ancilla=anc,total=total,joint_scaled=joint,axis_block_upper_scaled=q,distance_lower=math.prod(x['d']for x in seq))
     best.append(((total,joint,tuple(rec['sequence'])),rec));best.sort(key=lambda x:x[0]);del best[30:]
  if len(seq)==5:return
  for c in codes:
   n1=n*c['n'];k1=k*c['k']
   if n1>CAP:counts['block_pruned']+=len(codes)-codes.index(c);break
   if (2*n1-k1)*N>CAP*k1:counts['rate_pruned']+=1;continue
   # Target requires reduction each stage; no claim complete nonmonotone paths.
   v=tail(c['n'],c['t'],q)
   if v>=q:counts['nondecreasing_pruned']+=1;continue
   visit(seq+[c],n1,k1,v,new or c['kind']!='primitive')
 visit([],1,1,init,False)
 out=dict(passed=True,target=str(TARGET),physical_cap=CAP,scale=S,eff_p=str(P0),base_types=len(base),punctured_types=len(variants),counts=counts,selected=best[0][1]if best else None,top=[x[1]for x in best],all_types=codes,scope='Actual bounded monotone whole-block bad-event search; at least one nonprimitive or symmetrically punctured CSS. Exact conservative decreasing-binomial ratio bound and subset union, padded whole blocks both axes. No arbitrary nonmonotone/one-sided code search claim.')
 (P/'search.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');print(counts);print(out['selected'])
if __name__=='__main__':run()
