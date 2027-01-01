import math,json,itertools
from functools import lru_cache
from pathlib import Path
D=Path(__file__).parent
N=10_000_000; TARGET=1e-8; MAXPHYS=367_244_874
PREV={(3,1),(5,2),(6,2),(6,3),(7,2),(7,3),(7,4)}
def codes():
 out=[]
 for m in range(3,10):
  n=(1<<m)-1;roots=set()
  for t in range(1,21):
   x=2*t-1
   for _ in range(m):roots.add(x);x=(2*x)%n
   if roots & {(-v)%n for v in roots}:break
   k=n-2*len(roots)
   if k>0:out.append((m,t,n,k))
 return out
C=codes(); p=(1-.998**14)/2
@lru_cache(None)
def tail(n,t,x):
 if x<=0:return 0.
 return min(1.,math.fsum(math.comb(n,i)*x**i*(1-x)**(n-i) for i in range(t+1,n+1)))
# rank code families by upper bound, cost; prune when even infinite capacity ratio exceeds baseline. Use finite max block count bound (n <= maxphys); report actual visited.
best=[];visit=0;good=0

def rec(seq,n,k,q,new):
 global visit,good
 visit+=1
 if new and 2*N*q<=TARGET:
  tiles=(N+k-1)//k; f=tiles*(2*n-k)
  if f<=MAXPHYS:
   good+=1;best.append((f,2*N*q,seq,n,k));return
 if len(seq)>=5 or 2*n-k>MAXPHYS:return
 for m,t,a,b in C:
  nn=n*a;kk=k*b
  if 2*nn-kk>MAXPHYS or (2*nn-kk)*N>MAXPHYS*kk:continue
  qq=tail(a,t,q)
  if qq>=q:continue
  rec(seq+[(m,t,a,b)],nn,kk,qq,new or (m,t)not in PREV)
rec([],1,1,p,False)
# sort by footprint and display
best.sort();print('codes',len(C),'visited',visit,'qualified',good);print(*best[:20],sep='\n');(D/'search.json').write_text(json.dumps({'codes':C,'visited':visit,'qualified':good,'best':best[:100],'scope':'floating search filter only, exact verification required'},indent=2))
