"""Plan ideal outer CSS protection over bounded noisy inner circuit terminal readout."""
import math,json
from pathlib import Path
from fractions import Fraction
from scipy.optimize import milp,Bounds,LinearConstraint
import numpy as np
D=Path(__file__).parent;R=D.parent.parent.parent
N=10_000_000; TARGET=1e-23
qs=[float(Fraction(json.load(open(R/f'qos-nexus-qec-r5/certificate/optimized-{b}13.json'))['per_memory_upper']))for b in 'xz'];q0=max(qs)
codes=[]
for m in range(3,12):
 n=(1<<m)-1;roots=set()
 for t in range(1,65):
  z=2*t-1
  for _ in range(m):roots.add(z);z=2*z%n
  if roots&{(-s)%n for s in roots}:break
  k=n-2*len(roots)
  if k>0:codes.append((m,t,n,k))
def tail(n,t,x):
 if x<=0:return 0.
 if x*n>t+1:return 1.
 a=math.exp(math.lgamma(n+1)-math.lgamma(t+2)-math.lgamma(n-t)+(t+1)*math.log(x)+(n-t-1)*math.log1p(-x));s=a
 for i in range(t+1,n):
  a*=((n-i)/(i+1))*x/(1-x);s+=a
  if a<s*1e-16 or a==0:break
 return min(1.,s)
# Every profile has <=100M inner circuit instances, and ratio<=10 (screen only).
states={(1,1):(q0,())};profiles={};counts=[]
while states:
 out={};trans=0
 for (n,k),(q,s)in states.items():
  for m,t,a,b in codes:
   nn=n*a;kk=k*b
   if nn>100_000_000 or nn>10*kk:continue
   qq=tail(a,t,q);trans+=1;old=out.get((nn,kk))
   if old is None or qq<old[0]:out[nn,kk]=(qq,s+((m,t,a,b),))
 for key,val in out.items():
  if 2*val[0]<=TARGET:
   old=profiles.get(key)
   if old is None or val[0]<old[0]:profiles[key]=val
 counts.append([len(states),trans,len(out)]);states=out
 print('depth',len(counts),counts[-1],len(profiles),flush=True)
items=sorted((n,k,2*q,s)for (n,k),(q,s)in profiles.items());front=[]
for x in items:
 if not any(y[1]>=x[1] and y[2]<=x[2] for y in front):front.append(x)
hom=min((math.ceil(N/k)*n,math.ceil(N/k)*q,s,n,k)for n,k,q,s in items if math.ceil(N/k)*q<=TARGET)
print('hom',hom,'items',len(items),'front',len(front),flush=True)
best=None
for margin in [.999999,.99]:
 A=np.array([[x[1]/N for x in front],[x[2]/TARGET for x in front]])
 res=milp(np.array([x[0]/N for x in front]),integrality=np.ones(len(front)),bounds=Bounds(np.zeros(len(front)),np.array([math.ceil(N/x[1])+1 for x in front])),constraints=LinearConstraint(A,[1,0],[np.inf,margin]),options={'time_limit':30,'mip_rel_gap':0.00001})
 if res.x is None:continue
 takes=[(int(c),x) for c,x in zip(np.rint(res.x).astype('int64'),front)if c]
 n=sum(c*x[0]for c,x in takes);k=sum(c*x[1]for c,x in takes);q=sum(c*x[2]for c,x in takes)
 print('mix',n,k,q,takes,flush=True)
 if k>=N and q<=TARGET and(best is None or n<best[0]):best=(n,k,q,takes)
r={'basis_inner_bounds_display':qs,'catalog':codes,'depth_counts':counts,'profiles':len(items),'frontier':len(front),'hom':hom,'best':best,'scope':'float exploratory screen with ratio cap; exact selected bounds separately verified.'}
(D/'search.json').write_text(json.dumps(r))
