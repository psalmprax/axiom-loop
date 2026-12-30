"""Finite embedded local/global CRT lattice reconstruction over Z.
No arbitrary adelic stack or unbounded arithmetic claims.
"""
from functools import reduce
from itertools import combinations
from math import gcd,lcm,prod
import sympy as sp
from sympy.matrices.normalforms import hermite_normal_form
class Refused(ValueError):pass
def need(k,msg):
 if not k:raise Refused(msg)
def factor(N):
 need(type(N)is int and N>=1,'positive integer conductor')
 out={};a=N
 p=2
 while p*p<=a:
  while a%p==0:out[p]=out.get(p,0)+1;a//=p
  p=3 if p==2 else p+2
 if a>1:out[a]=out.get(a,0)+1
 return out
def mat(A):return sp.Matrix(A)
def arr(A):return [[int(x)for x in A.row(i)]for i in range(A.rows)]
def hnf(columns,n):
 A=mat(columns)
 need(A.rows==n,'dimension mismatch')
 H=hermite_normal_form(A)
 need(H.shape==(n,n),'full rank required')
 return H
def residues(B,m):return B.applyfunc(lambda x:int(x)%m)
def crt_idem(N,m):
 k=N//m
 return (k*pow(k,-1,m))%N
def validate(data):
 need(type(data)is dict and set(data)=={'n','N','D','locals'},'invalid input keys')
 n,N,D,ls=(data[k]for k in ('n','N','D','locals'))
 need(type(n)is int and 1<=n<=6,'dimension outside implementation bound')
 need(type(D)is int and 1<=D<=10**7,'invalid denominator')
 need(type(N)is int and 1<=N<=10**7,'invalid conductor')
 f=factor(N);need(type(ls)is list and len(ls)==len(f),'incomplete prime support')
 seen=set()
 for r in ls:
  need(type(r)is dict and set(r)=={'p','a','generators'},'invalid local record')
  p,a,G=r['p'],r['a'],r['generators']
  need(type(p)is int and type(a)is int and p in f and a==f[p] and p not in seen,'wrong, nonprime or duplicate prime-power chart')
  seen.add(p);m=p**a
  need(type(G)is list and len(G)==n and all(type(r)is list for r in G),'invalid local generator dimensions')
  k=len(G[0]);need(0<=k<=32 and all(len(r)==k and all(type(v)is int and 0<=v<m for v in r)for r in G),'invalid residue or generator count')
 return n,N,D,ls
def from_matrix_cols(n,G):
 if len(G[0])==0:return sp.zeros(n,0)
 return mat(G)
def reconstruct(data):
 n,N,D,ls=validate(data);C=N*sp.eye(n);loc=[]
 for r in ls:
  p,a,G=r['p'],r['a'],r['generators'];m=p**a;e=crt_idem(N,m);M=from_matrix_cols(n,G)
  assert e%m==1 and all(e%(t['p']**t['a'])==0 for t in ls if t['p']!=p)
  C=C.row_join(e*M)
  H=hermite_normal_form((m*sp.eye(n)).row_join(M))
  need(H.shape==(n,n),'local preimage not full rank')
  loc.append({'p':p,'a':a,'modulus':m,'idempotent':e,'preimage_hnf':arr(H),'index':abs(int(H.det()))})
 H=hermite_normal_form(C);assert H.shape==(n,n)
 idx=abs(int(H.det()));assert idx==prod(z['index']for z in loc)
 return {'integral_hnf':arr(H),'denominator':D,'index':idx,'locals':loc,'crt_generator_matrix':arr(C)}
def integral_member(B,z):
 # Independent exact rational solve for general integral basis.
 v=B.inv()*sp.Matrix(z)
 return all(x.q==1 for x in v)
def extract(B,N,D=1):
 need(B.rows==B.cols and B.det()!=0,'full rank source required')
 n=B.rows
 # Literal conductor criterion: N B^{-1} integral; do not silently enlarge it.
 X=N*B.inv();need(all(v.q==1 for v in X),'conductor not contained in lattice')
 return {'n':n,'N':N,'D':D,'locals':[{'p':p,'a':a,'generators':arr(residues(B,p**a))}for p,a in factor(N).items()]}
def omit_chart(data,p):
 # Explicit unsafe comparison only; replace missing chart by full module.
 n,N,D,ls=validate(data)
 return {'n':n,'N':N,'D':D,'locals':[{'p':r['p'],'a':r['a'],'generators':arr(sp.eye(n))}if r['p']==p else r for r in ls]}
