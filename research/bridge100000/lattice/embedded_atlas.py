"""Finite embedded rational subspace atlas with an explicit positive Gram datum.
Small exact integer arithmetic, CRT, no arbitrary global absolute-shtuka claims.
"""
from itertools import combinations
from math import gcd,lcm,prod
from fractions import Fraction
import sympy as sp
from sympy.matrices.normalforms import hermite_normal_form
class Refused(ValueError):pass
def need(k,msg):
 if not k:raise Refused(msg)
def eye(n):return [[int(i==j)for j in range(n)]for i in range(n)]
def tr(A):return [list(x)for x in zip(*A)]
def mm(A,B):
 assert len(A[0])==len(B)
 Bt=tr(B);return [[sum(x*y for x,y in zip(row,col))for col in Bt]for row in A]
def mv(A,v):return [sum(x*y for x,y in zip(row,v))for row in A]
def cols(A,ids):return [[row[i]for i in ids]for row in A]
def cat(A,B):return [a+b for a,b in zip(A,B)]
def scalar(A,k):return [[k*x for x in row]for row in A]
def mod(A,m):return [[x%m for x in row]for row in A]
def arr(A):return [[int(x)for x in A.row(i)]for i in range(A.rows)]
def factor(N):
 need(type(N)is int and N>=1,'positive conductor')
 f={};p=2
 while p*p<=N:
  while N%p==0:f[p]=f.get(p,0)+1;N//=p
  p=3 if p==2 else p+2
 if N>1:f[N]=1
 return f
def bareiss(a):
 a=[list(r)for r in a];n=len(a);sign=1;prev=1
 if not n:return 1
 for k in range(n-1):
  p=next((i for i in range(k,n)if a[i][k]),None)
  if p is None:return 0
  if p!=k:a[k],a[p]=a[p],a[k];sign=-sign
  pivot=a[k][k]
  for i in range(k+1,n):
   for j in range(k+1,n):
    x=a[i][j]*pivot-a[i][k]*a[k][j];assert x%prev==0;a[i][j]=x//prev
   a[i][k]=0
  prev=pivot
 return sign*a[-1][-1]
def normal(A):
 H=arr(hermite_normal_form(sp.Matrix(A)));need(len(H)==len(H[0]),'rank deficient local preimage')
 return H
def dim(A,n,r):
 return type(A)is list and len(A)==n and all(type(z)is list and len(z)==r and all(type(x)is int for x in z)for z in A)
def validate(d):
 need(type(d)is dict and set(d)=={'P','T','N','D','locals','M','claimed_gram'},'invalid keys')
 P=d['P'];need(type(P)is list and 2<=len(P)<=6 and type(P[0])is list,'ambient shape')
 n=len(P);r=len(P[0]);need(1<=r<n and dim(P,n,r),'rank-deficient chart shape')
 T=d['T'];need(dim(T,r,n) and mm(T,P)==eye(r),'invalid saturated embedding witness TP=I')
 N,D=d['N'],d['D'];need(type(N)is int and 1<=N<=10**7 and type(D)is int and 1<=D<=10**7,'invalid conductor/denominator')
 f=factor(N);ls=d['locals'];need(type(ls)is list and len(ls)==len(f),'incomplete prime support')
 seen=set()
 for x in ls:
  need(type(x)is dict and set(x)=={'p','a','generators'},'local keys')
  p,a,G=x['p'],x['a'],x['generators']
  need(type(p)is int and type(a)is int and p in f and a==f[p] and p not in seen,'invalid prime chart')
  seen.add(p);m=p**a
  need(type(G)is list and len(G)==r and type(G[0])is list and 0<=len(G[0])<=16 and dim(G,r,len(G[0])) and all(0<=u<m for row in G for u in row),'local generator residues')
 M=d['M'];need(dim(M,n,n) and M==tr(M),'metric must be integral symmetric')
 need(all(bareiss([row[:j]for row in M[:j]])>0 for j in range(1,n+1)),'metric not positive definite')
 gram=mm(mm(tr(P),M),P);need(d['claimed_gram']==gram,'Gram claim inconsistent with embedded metric')
 return n,r
def reconstruct(d):
 n,r=validate(d);P,T,N,D,ls,M=(d[k]for k in ('P','T','N','D','locals','M'))
 C=scalar(eye(r),N);loc=[]
 for z in ls:
  p,a,G=z['p'],z['a'],z['generators'];m=p**a;k=N//m;e=k*pow(k,-1,m)%N
  assert e%m==1 and all(e%(t['p']**t['a'])==0 for t in ls if t['p']!=p)
  C=cat(C,scalar(G,e));H=normal(cat(scalar(eye(r),m),G));loc.append({'p':p,'a':a,'index':abs(bareiss(H)),'preimage_hnf':H})
 H=normal(C);idx=abs(bareiss(H));assert idx==prod(z['index']for z in loc)
 B=mm(P,H);Gram=mm(mm(tr(B),M),B)
 return {'chart_hnf':H,'ambient_numerator_basis':B,'denominator':D,'index_in_saturation':idx,'locals':loc,'chart_gram_numerator':d['claimed_gram'],'lattice_gram_numerator':Gram,'gram_denominator':D*D,'squared_covolume':str(Fraction(bareiss(Gram),D**(2*r)))}
def tri_member(H,z):
 n=len(z);x=[0]*n
 for i in range(n-1,-1,-1):
  q,b=divmod(z[i]-sum(H[i][j]*x[j]for j in range(i+1,n)),H[i][i])
  if b:return False
  x[i]=q
 return True
def member(d,res,z):
 # z is integral point after multiplying rational query by D.
 n=len(d['P']);need(len(z)==n and all(type(x)is int for x in z),'scaled point must be integral')
 y=mv(d['T'],z)
 return mv(d['P'],y)==z and tri_member(res['chart_hnf'],y)
