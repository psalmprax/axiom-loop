"""Finite cyclic semilinear descent gluing. Exact field and independent F_p matrix oracle.
No claim to define an absolute shtuka; this is a finite-field Galois descent specialization.
"""
from pathlib import Path
from functools import lru_cache
from math import gcd,lcm
from collections import Counter
import json,random,hashlib,time
import numpy as np
import sympy as sp
R=Path(__file__).parent
SEED=320479061

@lru_cache(None)
def modulus(p,m):
 if (p,m)==(2,12):c=[(0x1053>>i)&1 for i in range(13)]
 else:
  r=random.Random(310603+p*100+m);x=sp.Symbol('x')
  while True:
   c=[r.randrange(1,p)]+[r.randrange(p) for _ in range(m-1)]+[1]
   if sp.Poly(sum(a*x**i for i,a in enumerate(c)),x,modulus=p).is_irreducible:break
 x=sp.Symbol('x');assert sp.Poly(sum(a*x**i for i,a in enumerate(c)),x,modulus=p).is_irreducible
 return tuple(c)

class Field:
 def __init__(self,p,m):self.p=p;self.m=m;self.q=p**m;self.mod=modulus(p,m);self.basis=tuple(p**i for i in range(m));self.low=sum(c*p**i for i,c in enumerate(self.mod[:-1]))
 def digits(self,a):
  out=[]
  for _ in range(self.m):out.append(a%self.p);a//=self.p
  return out
 def pack(self,c):return sum(int(x%self.p)*b for x,b in zip(c,self.basis))
 def add(self,a,b):return a^b if self.p==2 else self.pack([x+y for x,y in zip(self.digits(a),self.digits(b))])
 def neg(self,a):return a if self.p==2 else self.pack([-x for x in self.digits(a)])
 def sub(self,a,b):return self.add(a,self.neg(b))
 @lru_cache(maxsize=250000)
 def mul(self,a,b):
  p,m=self.p,self.m
  if not a or not b:return 0
  if a==1:return b
  if b==1:return a
  if p==2:
   z=0
   while b:
    if b&1:z^=a
    b>>=1;a<<=1
    if a&self.q:a^=self.q|self.low
   return z
  u=self.digits(a);z=[0]*m
  for digit in self.digits(b):
   if digit:z=[(x+digit*y)%p for x,y in zip(z,u)]
   lead=u[-1];u=[0]+u[:-1]
   if lead:u=[(x-lead*c)%p for x,c in zip(u,self.mod)]
  return self.pack(z)
 def power(self,a,n):
  z=1
  while n:
   if n&1:z=self.mul(z,a)
   a=self.mul(a,a);n//=2
  return z
 def inv(self,a):assert a;return self.power(a,self.q-2)
 @lru_cache(maxsize=100000)
 def frob(self,a,k):
  for _ in range(k%self.m):a=self.power(a,self.p)
  return a
 # Independent oracle arithmetic: polynomial convolution + long monic division, not multiply/shift.
 @lru_cache(maxsize=200000)
 def oracle_mul(self,a,b):
  p=self.p;m=self.m;A=self.digits(a);B=self.digits(b);z=[0]*(2*m-1)
  for i,v in enumerate(A):
   for j,w in enumerate(B):z[i+j]+=v*w
  for k in range(len(z)-1,m-1,-1):
   d=z[k]%p
   for j,c in enumerate(self.mod):z[k-m+j]-=d*c
  return self.pack(z[:m])
 @lru_cache(maxsize=100000)
 def oracle_frob(self,a,k):
  for _ in range(k%self.m):
   z=1
   for _ in range(self.p):z=self.oracle_mul(z,a)
   a=z
  return a
 def meta(self):return {'p':self.p,'m':self.m,'modulus_coefficients_low_to_high':self.mod,'encoding':'base-p polynomial coefficients'}

@lru_cache(None)
def getfield(p,m):return Field(p,m)
def eye(n):return [[int(i==j)for j in range(n)]for i in range(n)]
def mm(F,A,B):
 assert len(A[0])==len(B)
 out=[[0]*len(B[0]) for _ in A]
 for i,row in enumerate(A):
  for k,a in enumerate(row):
   if a:
    for j,b in enumerate(B[k]):out[i][j]=F.add(out[i][j],F.mul(a,b))
 return out
def tw(F,A,k):return [[F.frob(a,k)for a in row]for row in A]
def inv(F,A):
 n=len(A);B=[r+e for r,e in zip(A,eye(n))]
 for j in range(n):
  p=next((i for i in range(j,n)if B[i][j]),None)
  if p is None:return None
  B[p],B[j]=B[j],B[p];v=F.inv(B[j][j]);B[j]=[F.mul(v,x)for x in B[j]]
  for i in range(n):
   if i!=j and B[i][j]:v=B[i][j];B[i]=[F.sub(x,F.mul(v,y))for x,y in zip(B[i],B[j])]
 return [b[n:]for b in B]
def randomGL(F,n,r):
 while True:
  A=[[r.randrange(F.q)for _ in range(n)]for _ in range(n)]
  if inv(F,A)is not None:return A

def compose(F,g,h):
 A,a=g;B,b=h;return mm(F,A,tw(F,B,a)),(a+b)%F.m
def power(F,g,n):
 A=eye(len(g[0]));k=0
 for _ in range(n):A,k=compose(F,(A,k),g)
 return A,k
def gauge(F,A,a,C):return mm(F,mm(F,C,A),tw(F,inv(F,C),a))
def fromgauge(F,C,a):return gauge(F,eye(len(C)),a,C)
def exponent(a,target,m):
 d=gcd(a,m);n=m//d
 assert target%d==0
 return 0 if n==1 else (target//d)*pow(a//d,-1,n)%n

def criterion(F,A,a,B,b):
 n=len(A);I=(eye(n),0);a%=F.m;b%=F.m;g=A,a;h=B,b
 d1,d2=gcd(a,F.m),gcd(b,F.m);n1,n2=F.m//d1,F.m//d2;d=gcd(d1,d2);L=lcm(d1,d2)%F.m
 invertible=inv(F,A)is not None and inv(F,B)is not None
 norm1=power(F,g,n1)==I;norm2=power(F,h,n2)==I;commute=compose(F,g,h)==compose(F,h,g)
 r1,r2=exponent(a,L,F.m),exponent(b,L,F.m);overlap=power(F,g,r1)==power(F,h,r2)
 ok=invertible and norm1 and norm2 and commute and overlap
 out={'invertible':invertible,'norm_a':norm1,'norm_b':norm2,'commute':commute,'overlap_equal':overlap,'valid':ok,'d':d,'orders':[n1,n2],'intersection_generator_power':L,'intersection_action_powers':[r1,r2]}
 if ok:
  # Independent Bezout search in small finite subgroup, only positive powers needed.
  i,j=next((i,j)for i in range(n1)for j in range(n2)if (a*i+b*j)%F.m==d%F.m)
  f=compose(F,power(F,g,i),power(F,h,j));N=F.m//d
  assert power(F,f,N)==I and power(F,f,a//d)==g and power(F,f,b//d)==h
  out['global_generator']={'coefficients':f[0],'sigma_power':f[1],'local_exponents':[i,j],'order':N}
 return out

def lin(F,A,k):
 r,s=len(A),len(A[0]);m=F.m;M=np.zeros((r*m,s*m),dtype=np.int64)
 for i in range(r):
  for j in range(s):
   for l,x in enumerate(F.basis):M[i*m:(i+1)*m,j*m+l]=F.digits(F.oracle_mul(A[i][j],F.oracle_frob(x,k)))
 return M
def rref(A,p):
 B=np.array(A,dtype=np.int64)%p;n,m=B.shape;k=0;piv=[]
 for j in range(m):
  ix=np.flatnonzero(B[k:,j]);
  if not len(ix):continue
  i=k+int(ix[0]);B[[i,k]]=B[[k,i]];B[k]=B[k]*pow(int(B[k,j]),-1,p)%p
  for idx in np.flatnonzero(B[:,j]):
   if idx!=k:B[idx]=(B[idx]-B[idx,j]*B[k])%p
  piv.append(j);k+=1
  if k==n:break
 return B,piv
def rank(A,p):return len(rref(A,p)[1])
def null_basis(A,p):
 B,piv=rref(A,p);n=B.shape[1];free=[j for j in range(n)if j not in piv];out=[]
 for j in free:
  x=np.zeros(n,dtype=np.int64);x[j]=1
  for i,k in enumerate(piv):x[k]=-B[i,j]%p
  out.append(x)
 return out

def oracle(F,A,a,B,b):
 p,m=F.p,F.m;n=len(A);dim=n*m;I=np.eye(dim,dtype=np.int64);X,Y=lin(F,A,a),lin(F,B,b)
 d1,d2=gcd(a,m),gcd(b,m);n1,n2=m//d1,m//d2;d=gcd(d1,d2)
 mul=lambda U,V:U@V%p
 px=[I];py=[I]
 for _ in range(n1):px.append(mul(px[-1],X))
 for _ in range(n2):py.append(mul(py[-1],Y))
 norm1=np.array_equal(px[-1],I);norm2=np.array_equal(py[-1],I);commute=np.array_equal(mul(X,Y),mul(Y,X));invertible=rank(X,p)==dim and rank(Y,p)==dim
 local_overlap=True
 # Compare *every* exponent pair representing same Galois element, including intersection.
 for i in range(n1):
  for j in range(n2):
   if (i*a-j*b)%m==0 and not np.array_equal(px[i],py[j]):local_overlap=False
 assignments={};collisions=0
 for i in range(n1):
  for j in range(n2):
   e=(a*i+b*j)%m;Z=mul(px[i],py[j]);prior=assignments.get(e)
   if prior is not None and not np.array_equal(prior,Z):collisions+=1
   else:assignments[e]=Z
 ok=invertible and norm1 and norm2 and commute and collisions==0
 # Verify actual group law on complete generated subgroup, not just presentation.
 badlaw=0
 if ok:
  for i,U in assignments.items():
   for j,V in assignments.items():badlaw+=not np.array_equal(mul(U,V),assignments[(i+j)%m])
  assert badlaw==0 and len(assignments)==m//d
 fix=null_basis(np.vstack((X-I,Y-I))%p,p)
 span=[]
 for v in fix:
  coords=[F.pack(v[i*m:(i+1)*m])for i in range(n)]
  for z in F.basis:span.append([x for a0 in coords for x in F.digits(F.oracle_mul(z,a0))])
 Kspan=rank(np.array(span).T,p) if span else 0
 if ok:assert len(fix)==n*d and Kspan==dim
 return {'invertible':invertible,'norm_a':bool(norm1),'norm_b':bool(norm2),'commute':bool(commute),'overlap_equal':bool(local_overlap),'valid':bool(ok),'generated_elements':len(assignments),'same_exponent_conflicts':collisions,'group_law_failures_valid_only':int(badlaw),'fixed_Fp_dimension':len(fix),'fixed_K_span_dimension_over_Fp':Kspan,'expected_Fp_dimension_if_valid':n*d,'rank':n}

def check(F,A,a,B,b):
 c=criterion(F,A,a,B,b);o=oracle(F,A,a,B,b)
 assert all(c[k]==o[k]for k in ('invertible','norm_a','norm_b','commute','overlap_equal','valid')),(c,o)
 return c,o

def inter(F,A,a,B,b,C,D,M):
 # domain(A,B), codomain(C,D), M from domain to codomain.
 return mm(F,M,A)==mm(F,C,tw(F,M,a)) and mm(F,M,B)==mm(F,D,tw(F,M,b))
def hom_oracle(F,A,a,B,b,C,D,M):
 p,m=F.p,F.m;r,s=len(A),len(C);X,Y=lin(F,A,a),lin(F,B,b);U,V=lin(F,C,a),lin(F,D,b)
 def residual(Z):return np.concatenate(((Z@X-U@Z).ravel(),(Z@Y-V@Z).ravel()))%p
 Z=lin(F,M,0);ok=not np.any(residual(Z));columns=[]
 for i in range(s):
  for j in range(r):
   for z in F.basis:
    W=[[0]*r for _ in range(s)];W[i][j]=z;columns.append(residual(lin(F,W,0)))
 dim=len(columns)-rank(np.column_stack(columns),p)
 return bool(ok),dim

def params(r,i,small=False):
 p=(2,3,5)[i%3];m=([2,3,4,6]if small else [3,4,6,8,12])[i% (4 if small else 5)];F=getfield(p,m)
 a=r.randrange(1,m);b=r.randrange(1,m)
 return F,a,b

def case_descent(i,typ,r):
 F,a,b=params(r,i);n=2+i%4;C=randomGL(F,n,r);A=fromgauge(F,C,a);B=fromgauge(F,C,b)
 if typ=='singular':A=[row[:]for row in A];A[i%n]=[0]*n
 elif typ=='bad_order':
  p=(2,3,5)[i%3];m=3 if p==2 else 4 if p==3 else 6;F=getfield(p,m);n=2+i%4;a=1;b=2%m;C=randomGL(F,n,r);J=eye(n);J[0][1]=1;A=gauge(F,J,a,C);B=fromgauge(F,C,b)
 elif typ=='noncommuting':
  for _ in range(100):
   H=randomGL(F,n,r);B=fromgauge(F,H,b);c=criterion(F,A,a,B,b)
   if c['norm_a']and c['norm_b']and not c['commute']:break
  else:raise RuntimeError('noncommuting construction failed')
 elif typ=='overlap':
  p,m,a,b,jordan=[(2,12,2,3,3),(3,6,2,1,2),(5,10,2,1,2),(2,6,3,1,2),(3,12,4,2,2)][i%5];F=getfield(p,m);n=max(jordan,2+i%4);C=randomGL(F,n,r);J=eye(n)
  for j in range(jordan-1):J[j][j+1]=1
  A=fromgauge(F,C,a);B=gauge(F,J,b,C)
 c,o=check(F,A,a,B,b)
 if typ=='valid':assert c['valid'];status='pass'
 elif typ=='singular':assert not c['invertible']and not c['valid'];status='refused'
 elif typ=='bad_order':assert c['invertible'] and not c['norm_a'] and c['norm_b'] and c['commute'] and not c['valid'];status='refused'
 elif typ=='noncommuting':assert c['norm_a']and c['norm_b']and not c['commute']and not c['valid'];status='counterexample'
 else:assert c['norm_a']and c['norm_b']and c['commute']and not c['overlap_equal']and not c['valid'];status='counterexample'
 return {'input':{**F.meta(),'family':typ,'rank':n,'a':a,'b':b,'A':A,'B':B},'status':status,'criterion':c,'independent_prime_field_oracle':o}

def case_hom(i,valid,r):
 F,a,b=params(r,i,True);d=gcd(F.m,gcd(a,b));assert d<F.m
 n=2+i%2;s=2+(i//2)%2;P=randomGL(F,n,r);Q=randomGL(F,s,r);A=fromgauge(F,P,a);B=fromgauge(F,P,b);C=fromgauge(F,Q,a);D=fromgauge(F,Q,b)
 c1,o1=check(F,A,a,B,b);c2,o2=check(F,C,a,D,b);assert c1['valid']and c2['valid']
 def scalar():
  x=r.randrange(F.q);return F.power(x,(F.q-1)//(F.p**d-1)) if x else 0
 H=[[scalar()for _ in range(n)]for _ in range(s)];assert all(F.frob(v,d)==v for row in H for v in row)
 if not valid:
  z=next(z for z in range(F.q)if F.frob(z,d)!=z);H[0][0]=F.add(H[0][0],z)
 M=mm(F,mm(F,Q,H),inv(F,P));v=inter(F,A,a,B,b,C,D,M);o,dim=hom_oracle(F,A,a,B,b,C,D,M)
 assert v==o==valid and dim==d*n*s
 return {'input':{**F.meta(),'family':'valid_morphism'if valid else'invalid_morphism','domain_rank':n,'codomain_rank':s,'a':a,'b':b,'A':A,'B':B,'C':C,'D':D,'M':M},'status':'pass'if valid else'refused','criterion':{'equivariant':v,'domain_valid':c1['valid'],'codomain_valid':c2['valid'],'expected_Hom_Fp_dimension':d*n*s},'independent_prime_field_oracle':{'equivariant':o,'Hom_Fp_dimension':dim,'domain':o1,'codomain':o2}}

def main():
 r=random.Random(SEED);cases=[];families=[('valid',40),('singular',20),('bad_order',20),('noncommuting',20),('overlap',20),('valid_morphism',20),('invalid_morphism',20)];i=320;t=time.monotonic()
 for typ,count in families:
  for j in range(count):
   c=case_hom(j,typ=='valid_morphism',r)if typ.endswith('morphism')else case_descent(j,typ,r);c['id']=i;i+=1;cases.append(c);print(c['id'],typ,c['status'],flush=True)
  (R/'cases.json').write_text(json.dumps(cases,indent=2)+'\n')
 assert i==480 and len({hashlib.sha256(json.dumps(c['input'],sort_keys=True).encode()).hexdigest()for c in cases})==160
 out={'ids':[320,479],'cases':len(cases),'distinct_inputs':160,'families':dict(Counter(c['input']['family']for c in cases)),'status':dict(Counter(c['status']for c in cases)),'seconds':time.monotonic()-t,'scope':'finite cyclic semilinear Galois descent specialization; not absolute shtuka construction or universal theorem verification by tests'}
 (R/'summary.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
if __name__=='__main__':main()
