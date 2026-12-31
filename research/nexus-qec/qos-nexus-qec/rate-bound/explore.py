import itertools,random,math
from collections import Counter
import numpy as np
def span(rows):
 s=[0]
 for x in rows:s += [v^x for v in s]
 return s
def hamming(m):
 n=2**m-1;H=[sum(1<<j for j in range(n)if ((j+1)>>i)&1)for i in range(m)];S=span(H);kernel=[v for v in range(1<<n)if all((v&a).bit_count()%2==0 for a in H)]
 cos={}
 for v in kernel:
  k=min(v^s for s in S)
  if k not in cos or v.bit_count()<cos[k].bit_count():cos[k]=v
 reps=list(cos.values());return H,S,reps
def main():
 H,S,reps=hamming(4);print('reps',Counter(v.bit_count()for v in reps))
 n=15;xs=np.arange(1<<n,dtype=np.uint32);sy=np.zeros(1<<n,dtype=np.uint32)
 for j in range(n):sy^=((xs>>j)&1)*(j+1)
 corr=np.where(sy==0,0,np.left_shift(1,np.maximum(sy,1)-1)).astype(np.uint32);res=xs^corr
 pop=np.array([i.bit_count()for i in range(1<<n)],dtype=np.uint8)
 coeff={}
 for v in reps:
  if v==0:continue
  bad=(pop[res&v]&1).astype(bool);closure=bad.copy()
  for i in range(n):
   z=closure.reshape(-1,2*(1<<i));z[:,1<<i:]|=z[:,:1<<i]
  cc=np.bincount(pop[closure],minlength=n+1).tolist();coeff[v]=cc
 print('coeff2',Counter((v.bit_count(),c[2])for v,c in coeff.items()))
 def dot(a,b):return (a&b).bit_count()%2
 def dual(basis):
  result=[]
  for i in range(len(basis)):
   t=next((v for v in reps if all(dot(v,w)==(j==i)for j,w in enumerate(basis))),None)
   if t is None:return
   result.append(t)
  return result
 rng=random.Random(441);best=None
 line=[v for v in reps if v.bit_count()==3]
 # select bases among min-weight classes by rank modulo stabilizer
 for _ in range(30000):
  b=[];S0=set(S);pools=line.copy();rng.shuffle(pools)
  for v in pools:
   if v not in S0:
    b.append(v);S0|={x^v for x in S0}
    if len(b)==7:break
  if len(b)<7:continue
  z=dual(b);assert z is not None
  score=(max(coeff[v][2]for v in b+z),sum(coeff[v][2]for v in b+z),max(v.bit_count()for v in b+z))
  if best is None or score<best[0]:best=(score,b,z);print('best',best,flush=True)
 print(best)
 def prob(c,p):return sum(x*p**k*(1-p)**(n-k)for k,x in enumerate(c))
 p=(1-.998**14)/2
 # Steane exact monotone closure using m3
 def steane(p):
  n=7;return 1-(1-p)**n-n*p*(1-p)**(n-1)
 print('p0',p,'steane',steane(p))
 for start in [p,steane(p)]:
  q=start
  for l in range(1,8):
   q=max(prob(coeff[v],q)for v in best[1]+best[2]);print('start',start,'l',l,'q',q,'joint',2e7*q,'data ratio',((7 if start!=p else 1)*(15/7)**l),'total ratio',2*((7 if start!=p else 1)*(15/7)**l)-1)
if __name__=='__main__':main()
