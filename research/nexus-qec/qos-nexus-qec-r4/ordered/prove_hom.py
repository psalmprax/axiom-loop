"""Conservative exact homogeneous cost-cap obstruction (not a mixed packing bound)."""
import math,json,hashlib
from fractions import Fraction
from pathlib import Path
from functools import lru_cache
D=Path(__file__).parent
C=json.load(open(D/'screen.json'))['catalog']; N=10_000_000; S=10**100; TARGET=S//10**23; CAP=87_291_769
p=(1-Fraction(998,1000)**14)/2
@lru_cache(maxsize=500000)
def power_ceil(x,n):
 a=S
 while n:
  if n&1:a=(a*x+S-1)//S
  n>>=1
  if n:x=(x*x+S-1)//S
 return a
@lru_cache(maxsize=None)
def tail_lower(x,n,t):
 # True binomial complement with upper rounding on every lower-tail mass.
 # Compute r^n conservatively, then transition to r^(n-j) by ceil division.
 if x==0:return 0
 if x==S:return S
 rp=power_ceil(S-x,n);u=rp;xp=1;den=1
 for j in range(1,t+1):
  rp=power_ceil(S-x,n-j)
  xp*=x;den*=S
  u+=(math.comb(n,j)*xp*rp+den-1)//den
 return max(0,S-u)
states={(1,1):(p.numerator*S//p.denominator,1)};records=[]
min_bound=None; unresolved=[]
while states:
 out={};trans=represented=pruned=0
 for (n,k),(lo,orders) in states.items():
  for m,t,a,b in C:
   nn=n*a;kk=k*b;f=2*nn-kk
   if f>CAP or f*N>CAP*kk:pruned+=orders;continue
   trans+=1;represented+=orders
   ll=tail_lower(lo,a,t);old=out.get((nn,kk))
   if old is None:out[nn,kk]=(ll,orders)
   else:out[nn,kk]=(min(ll,old[0]),old[1]+orders)
 checked=0
 for (n,k),(lo,orders) in sorted(out.items()):
  tiles=(N+k-1)//k;cost=tiles*(2*n-k)
  if cost>CAP:continue
  checked+=1
  if min_bound is None or 2*tiles*lo<min_bound:min_bound=2*tiles*lo
  if 2*tiles*lo<=TARGET:unresolved.append([n,k,lo,orders,cost])
 records.append(dict(depth=len(records)+1,input_states=len(states),output_states=len(out),cost_cap_states=checked,actual_transitions=trans,represented_ordered_prefixes=represented,pruned_ordered_prefixes=pruned))
 print(records[-1],len(unresolved),flush=True);states=out
r=dict(passed=True,scale=S,cost_cap=CAP,target_upper=TARGET,minimum_lower=min_bound,unresolved=unresolved,homogeneous_no_go=not unresolved,depths=records,scope='All homogeneous ordered catalog products under cap, exact lower bound from a binomial complement with directed fixed-point ceiling. Unresolved are not counterexamples. No heterogeneous bound.')
(D/'homogeneous-proof.json').write_text(json.dumps(r,sort_keys=True));print('no-go',not unresolved,'min',float(Fraction(min_bound,S)),flush=True)
