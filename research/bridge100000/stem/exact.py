"""Small exact rational, polynomial and Gaussian-rational arithmetic substrate."""
from fractions import Fraction as F
from dataclasses import dataclass
from functools import reduce

def rat(x):return F(x)
def fmt(x):return str(F(x))
def vv(xs):return [fmt(x)for x in xs]
def ff(xs):return [F(x)for x in xs]
def pconst(x):return {(0,0):F(x)}if x else{}
def px():return {(1,0):F(1)}
def py():return {(0,1):F(1)}
def pa(*ps):
 o={}
 for p in ps:
  for k,v in p.items():o[k]=o.get(k,F(0))+v
 return {k:v for k,v in o.items()if v}
def ps(p,c):return {k:v*F(c)for k,v in p.items()if v*c}
def pm(a,b):
 o={}
 for (i,j),u in a.items():
  for (k,l),v in b.items():
   t=(i+k,j+l);o[t]=o.get(t,F(0))+u*v
 return {k:v for k,v in o.items()if v}
def pp(p,k):
 o=pconst(1)
 for _ in range(k):o=pm(o,p)
 return o
def pd(p,axis):
 return {(i-1,j)if axis==0 else(i,j-1):v*(i if axis==0 else j)for(i,j),v in p.items()if(i if axis==0 else j)}
def pe(p,u,v):return sum((a*u**i*v**j for(i,j),a in p.items()),F(0))
def pc(p,X,Y):return pa(*(ps(pm(pp(X,i),pp(Y,j)),u)for(i,j),u in p.items()))
def integral(p):return sum((v/F((i+1)*(j+1))for(i,j),v in p.items()),F(0))
def edge(p,axis,value):
 # Integrate other coordinate on [0,1], with no orientation sign.
 return sum((a*F(value)**(i if axis==0 else j)/F((j if axis==0 else i)+1)for(i,j),a in p.items()),F(0))
def ppack(p):return [[i,j,fmt(v)]for(i,j),v in sorted(p.items())]
def punpack(v):return {(int(i),int(j)):F(a)for i,j,a in v if F(a)}
@dataclass(frozen=True)
class Z:
 r:F=F(0);i:F=F(0)
 def __add__(self,a):
  a=z(a);return Z(self.r+a.r,self.i+a.i)
 __radd__=__add__
 def __neg__(self):return Z(-self.r,-self.i)
 def __sub__(self,a):return self+-z(a)
 def __rsub__(self,a):return z(a)+-self
 def __mul__(self,a):
  a=z(a);return Z(self.r*a.r-self.i*a.i,self.r*a.i+self.i*a.r)
 __rmul__=__mul__
 def c(self):return Z(self.r,-self.i)
 def norm(self):return self.r*self.r+self.i*self.i
 def __truediv__(self,a):
  a=z(a);d=a.norm();assert d;w=self*a.c();return Z(w.r/d,w.i/d)
 def __bool__(self):return bool(self.r or self.i)
def z(x=0,i=0):
 if isinstance(x,Z):return x
 return Z(F(x),F(i))
def zm(A):return [[z(x)for x in q]for q in A]
def ident(n):return [[z(i==j)for j in range(n)]for i in range(n)]
def ma(A,B):return [[x+y for x,y in zip(a,b)]for a,b in zip(A,B)]
def ms(A,c):return [[x*c for x in a]for a in A]
def mm(A,B):
 Bt=list(zip(*B))
 return [[sum((u*v for u,v in zip(a,b)),z())for b in Bt]for a in A]
def adj(A):return [[x.c()for x in a]for a in zip(*A)]
def tr(A):return sum((A[i][i]for i in range(len(A))),z())
def mv(A,v):return [sum((a*b for a,b in zip(q,v)),z())for q in A]
def ip(a,b):return sum((u.c()*v for u,v in zip(a,b)),z())
def outer(a,b=None):
 if b is None:b=a
 return [[x*y.c()for y in b]for x in a]
def density(vs):
 t=sum((x.norm()for v in vs for x in v),F(0));assert t
 n=len(vs[0]);A=[[z()for _ in range(n)]for _ in range(n)]
 for v in vs:A=ma(A,outer(v))
 return ms(A,F(1,t)),t
def kron(A,B):return [[A[i][j]*B[k][l]for j in range(len(A[0]))for l in range(len(B[0]))]for i in range(len(A))for k in range(len(B))]
def minv2(C):
 a,b=C[0];c,d=C[1];t=a*d-b*c;assert t
 return [[d/t,-b/t],[-c/t,a/t]]
def zpack(x):return [fmt(x.r),fmt(x.i)]
def zunpack(x):return z(*x)
def mpack(A):return [[zpack(x)for x in a]for a in A]
def munpack(A):return [[zunpack(x)for x in a]for a in A]
def vp(vs):return [zpack(v)for v in vs]
def vu(vs):return [zunpack(v)for v in vs]
def partial(A,da=2,db=2):return [[sum((A[i*db+b][j*db+b]for b in range(db)),z())for j in range(da)]for i in range(da)]
def weighted_partial(K,G,da=2,db=2):return [[sum((K[i*db+b][j*db+c]*G[c][b]for b in range(db)for c in range(db)),z())for j in range(da)]for i in range(da)]
