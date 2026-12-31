import math,json
from pathlib import Path
from scipy.optimize import milp,Bounds,LinearConstraint
import numpy as np
from collections import Counter
D=Path(__file__).parent
N=10_000_000; TARGET=1e-23; CAP=160_000_000
p=(1-.998**14)/2
codes=[]
for m in range(3,12):
 n=(1<<m)-1;roots=set()
 for t in range(1,65):
  x=2*t-1
  for _ in range(m):roots.add(x);x=(2*x)%n
  if roots & {(-v)%n for v in roots}:break
  k=n-2*len(roots)
  if k>0:codes.append((m,t,n,k))
def tail(n,t,x):
 if x<=0:return 0.
 if x*n>t+1:return 1.
 a=math.exp(math.lgamma(n+1)-math.lgamma(t+2)-math.lgamma(n-t)+(t+1)*math.log(x)+(n-t-1)*math.log1p(-x))
 s=a
 for i in range(t+1,n):
  a*=((n-i)/(i+1))*x/(1-x);s+=a
  if a < s*1e-16 or a==0:break
 return min(1.,s)
# DP by product coordinates; order minimizer preserves monotonic tail.
states={(1,1):(p,())};profiles={};counts=[]
while states:
 out={};trans=0
 for (n,k),(q,s) in states.items():
  for m,t,a,b in codes:
   nn=n*a;kk=k*b;f=2*nn-kk
   if f>CAP or f*N>CAP*kk:continue
   qq=tail(a,t,q);trans+=1
   old=out.get((nn,kk))
   if old is None or qq<old[0]:out[nn,kk]=(qq,s+((m,t,a,b),))
 for key,val in out.items():
  if 2*val[0]<=TARGET:
   old=profiles.get(key)
   if old is None or val[0]<old[0]:profiles[key]=val
 counts.append([len(states),trans,len(out)]);states=out
 print('depth',len(counts),counts[-1],len(profiles),flush=True)
items=sorted((2*n-k,k,2*q,s,n) for (n,k),(q,s) in profiles.items())
# limit each coordinate exact integer; risk conservative rounding verified separately.
front=[]
for x in items:
 if not any(y[1]>=x[1] and y[2]<=x[2] for y in front):
  front.append(x)
print('catalog',len(codes),'profiles',len(items),'front',len(front),flush=True)
hom=min((math.ceil(N/k)*f,math.ceil(N/k)*q,s,n,k) for f,k,q,s,n in items if math.ceil(N/k)*q<=TARGET)
print('hom',hom,flush=True)
best=None
for margin in [.999999,.999,.99]:
 A=np.array([[x[1]/N for x in front],[x[2]/TARGET for x in front]])
 res=milp(np.array([x[0]/N for x in front]),integrality=np.ones(len(front)),bounds=Bounds(np.zeros(len(front)),np.array([math.ceil(N/x[1])+1 for x in front])),constraints=LinearConstraint(A,[1,0],[np.inf,margin]),options={'time_limit':30,'mip_rel_gap':0.00001})
 if res.x is None:print(res.message);continue
 z=np.rint(res.x).astype('int64');takes=[(int(c),x) for c,x in zip(z,front) if c]
 cost=sum(c*x[0] for c,x in takes);k=sum(c*x[1] for c,x in takes);q=sum(c*x[2] for c,x in takes)
 print('mix',cost,k,q,takes,res.message,flush=True)
 if k>=N and q<=TARGET and (best is None or cost<best[0]):best=(cost,k,q,takes)
 r={'catalog':codes,'depth_counts':counts,'profiles':len(items),'front':len(front),'hom':hom,'best':best,'scope':'Float screen; no exact optimality claim; ratio cap heuristic for mixed. Each selected recurrence independently verified rationally.'}
 (D/'screen.json').write_text(json.dumps(r))
