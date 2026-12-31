import math,json,heapq
from pathlib import Path
D=Path(__file__).parent
N=10_000_000; TARGET=1e-23; CAP=130_000_000
p=(1-.998**14)/2
codes=[]
for m in range(3,14):
 n=(1<<m)-1;roots=set()
 for t in range(1,120):
  x=2*t-1
  for _ in range(m):roots.add(x);x=(2*x)%n
  if roots & {(-v)%n for v in roots}:break
  k=n-2*len(roots)
  if k>0:codes.append((m,t,n,k))
def tail(n,t,x):
 if x<=0:return 0.
 # ratio recurrence from leading term; fast for rare tails. For unimproved input, conservative pruning harmless for exploratory filter.
 if x*n>t+1:return 1.
 a=math.exp(math.lgamma(n+1)-math.lgamma(t+2)-math.lgamma(n-t)+(t+1)*math.log(x)+(n-t-1)*math.log1p(-x))
 s=a
 for i in range(t+1,n):
  a*=((n-i)/(i+1))*x/(1-x);s+=a
  if a < s*1e-16 or a==0:break
 return min(1.,s)
visit=0;good=0;profiles={};hom=[]
def rec(seq,n,k,q,new):
 global visit,good
 visit+=1
 if q<=TARGET/2 and 2*N*q/k<=.99*TARGET:
  f=2*n-k;tiles=(N+k-1)//k
  if f<=CAP:
   # Keep minimum error for identical dimensions.
   key=(n,k);old=profiles.get(key)
   if old is None or q<old[0]:profiles[key]=(q,seq,new)
   if tiles*f<=CAP and new:hom.append((tiles*f,2*tiles*q,seq,n,k,tiles))
   good+=1
  # even if target met, additional layer may improve allocation but risks too much. Continue if dimension fit.
 if len(seq)>=5 or 2*n-k>CAP:return
 for m,t,a,b in codes:
  nn=n*a;kk=k*b;f=2*nn-kk
  if f>CAP or f*N>CAP*kk:continue
  qq=tail(a,t,q)
  if qq>=q:continue
  rec(seq+[(m,t,a,b)],nn,kk,qq,new or m>=12)
rec([],1,1,p,False)
print('codes',len(codes),'nodes',visit,'qualified',good,'unique',len(profiles),flush=True)
hom.sort();print('hom>=10',hom[:5],flush=True)
# For a mixed tile portfolio, all candidate lanes independently bounded by target/(2N). For each capacity retain smallest cost (tie smaller bound).
items=[]
for (n,k),(q,s,new) in profiles.items():
 f=2*n-k;items.append((f,k,q,s,n,new))
# prune cost/capacity dominated; this is a search screen, not proof of global optimum.
items.sort();front=[];maxk=0
for x in items:
 if x[1]>maxk:front.append(x);maxk=x[1]
# cheapest resource combinations up to 6 tiles, dynamic frontier exact integer footprints but float risk filter.
from bisect import bisect_left
states=[(0,0,[])]
best=None
for count in range(1,120):
 nxt=[]
 for cost,k,seq in states:
  for i,x in enumerate(front):
   f,kk,q,s,n,new=x;c=cost+f;cap=k+kk
   if c>CAP or best and c>=best[0]:continue
   if cap>=N:best=(c,cap,seq+[i]);continue
   nxt.append((c,cap,seq+[i]))
 nxt.sort();states=[];maxcap=0
 for state in nxt:
  if state[1]>maxcap:states.append(state);maxcap=state[1]
 print('tiles',count,'front',len(states),'best',best,flush=True)
 if not states:break
res={'screen_nodes':visit,'screen_qualified':good,'distinct_dimensions':len(profiles),'catalog':codes,'hom_new':hom[:30],'mixed_best':{'cost':best[0],'capacity':best[1],'tiles':[front[i] for i in best[2]]}if best else None,'frontier_count':len(front),'screen_profiles':items,'scope':'whole-block event numerical search filter with exact selected verification required; no global optimality'}
(D/'search.json').write_text(json.dumps(res,indent=2));print(json.dumps(res['mixed_best'],indent=2))
