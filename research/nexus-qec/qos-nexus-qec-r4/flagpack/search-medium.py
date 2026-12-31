import math,json,collections
from pathlib import Path
D=Path(__file__).parent
p=(1-.998**14)/2;N=10_000_000;TARGET=1e-23;CAP=54_270_123
inners=[(511,241,15,17/497),(127,43,6,959/7381)]
def bad(n,t,r):
 def prob(w):return math.exp(math.lgamma(n+1)-math.lgamma(w+1)-math.lgamma(n-w+1)+w*math.log(p)+(n-w)*math.log1p(-p))
 q=math.fsum(prob(w)for w in range(t+1,n+1));e=math.fsum(prob(w)for w in range(t+3,n+1))+r*(prob(t+1)+prob(t+2));return q,e
# Direct distribution on sum of categorical costs, overflow bin used to avoid cancellation.
def tails(n,maxT,q,e):
 K=2*maxT+1; a=[0.0]*(K+1);a[0]=1.;s=q-e
 for j in range(n):
  b=[0.0]*(K+1)
  for i in range(K):
   x=a[i];b[i]+=x*(1-q);b[min(K,i+1)]+=x*s;b[min(K,i+2)]+=x*e
  b[K]+=a[K];a=b
 return [math.fsum(a[2*t+1:]) for t in range(maxT+1)]
items=[]; catalog=[]
for m in range(3,13):
 n=(1<<m)-1;roots=set()
 for t in range(1,100):
  x=2*t-1
  for _ in range(m):roots.add(x);x=(2*x)%n
  if roots & {(-v)%n for v in roots}:break
  k=n-2*len(roots)
  if k>0:catalog.append((m,n,k,t))
for n,k,t,r in inners:
 q,e=bad(n,t,r);print('inner',n,t,q,e,flush=True)
 for m in range(3,13):
  cs=[a for a in catalog if a[0]==m];out=cs[0][1];maxT=max(x[3]for x in cs);ts=tails(out,maxT,q,e)
  for m,no,ko,to in cs:
   assert out==no
   nn=n*no;kk=k*ko;cost=2*nn-kk;err=ts[to]
   if cost<=CAP and 2*err*N/kk<=.99*TARGET:items.append((cost,kk,err,[(n,k,t),(no,ko,to)]))
items.sort();print('items',len(items));
front=[];maxk=0
for x in items:
 if x[1]>maxk:front.append(x);maxk=x[1]
# resource minimization exact integer packing for bounded count, risk screened per-capacity.
states=[(0,0,[])];best=None
for cnt in range(1,257):
 nxt=[]
 for cost,k,seq in states:
  for i,(f,kk,q,s) in enumerate(front):
   c=cost+f;cap=k+kk
   if c>CAP or best and c>=best[0]:continue
   if cap>=N:best=(c,cap,seq+[i]);continue
   nxt.append((c,cap,seq+[i]))
 nxt.sort();states=[];maxcap=0
 for state in nxt:
  if state[1]>maxcap:states.append(state);maxcap=state[1]
 if not states:break
 if cnt%20==0:print(cnt,'states',len(states),'best',best,flush=True)
print('best',best)
b={'catalog_count':len(catalog),'candidate_count':len(items),'frontier':front,'selected':{'physical':best[0],'capacity':best[1],'tiles':[front[i]for i in best[2]],'joint_estimate':2*sum(front[i][2]for i in best[2])}if best else None,'scope':'floating numerical filter, conditional on exact erasure proof and physical flag availability, no exact certificate yet'}
(D/'search-medium.json').write_text(json.dumps(b,indent=2));print(b['selected'])
