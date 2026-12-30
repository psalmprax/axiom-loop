"""Exact output-permutation factorization: M=R F and M^-T=R F^-T.
Virtual column pivoting on F yields elementary circuit with no physical swaps.
Body addresses of both quantum coordinates and dual classical mask bits absorb R.
"""
from build_frob import matrices,lin_ops,apply

def virtual(cols):
 n=len(cols);rows=cols[:];loc=list(range(n));elim=[]
 for i in range(n):
  p=next(j for j in range(i,n)if rows[j]>>i&1)
  if p!=i:rows[i],rows[p]=rows[p],rows[i];loc[i],loc[p]=loc[p],loc[i]
  for j in range(n):
   if j!=i and rows[j]>>i&1:rows[j]^=rows[i];elim.append((loc[i],loc[j]))
 assert rows==[1<<i for i in range(n)]
 qops=[(b,a)for a,b in elim];cops=[(b,a)for a,b in qops]
 return qops,cops,loc

def check(k):
 f,fi,dual,duali,t,ti,dest=matrices(k);qo,co,loc=virtual(f)
 for mat,ops in [(f,qo),(dual,co)]:
  for j in range(12):
   v=1<<j
   for a,b in ops:v^=((v>>a)&1)<<b
   wanted=sum(((mat[j]>>i)&1)<<loc[i]for i in range(12));assert v==wanted
 return qo,co,loc
if __name__=='__main__':
 q,c,r=check(1);print(q,c,r,len(q),len(c))
