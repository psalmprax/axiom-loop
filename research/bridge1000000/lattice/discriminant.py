"""Exact bounded discriminant pairing and integral/even overlattice gluing.
Integer arithmetic only; ranks 1–3, finite subgroup closure bounded by 4096.
"""
from itertools import combinations,permutations
from math import gcd,lcm,prod
class Refused(ValueError):pass
def need(k,msg):
 if not k:raise Refused(msg)
def eye(n):return [[int(i==j)for j in range(n)]for i in range(n)]
def tr(A):return [list(x)for x in zip(*A)]
def mm(A,B):
 assert len(A[0])==len(B)
 Bt=tr(B);return [[sum(x*y for x,y in zip(row,col))for col in Bt]for row in A]
def mv(A,v):return [sum(x*y for x,y in zip(row,v))for row in A]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cols(A,ids):return [[row[i]for i in ids]for row in A]
def cat(A,B):return [a+b for a,b in zip(A,B)]
def scalar(A,k):return [[k*x for x in row]for row in A]
def divide(A,d):
 assert all(x%d==0 for row in A for x in row)
 return [[x//d for x in row]for row in A]
def det(A):
 n=len(A)
 if n==0:return 1
 if n==1:return A[0][0]
 if n==2:return A[0][0]*A[1][1]-A[0][1]*A[1][0]
 a,b,c=A;return a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
def adj(A):
 n=len(A);return [[(-1)**(i+j)*det([[A[a][b]for b in range(n)if b!=i]for a in range(n)if a!=j])for j in range(n)]for i in range(n)]
def ediv(a,b):
 # g>=0, x*a+y*b=g, no floating-point arithmetic.
 oa,ob=a,b;a,b=abs(a),abs(b);x,u=1,0;y,v=0,1
 while b:q,r=divmod(a,b);a,b=b,r;x,u=u,x-q*u;y,v=v,y-q*v
 return a,x if oa>=0 else -x,y if ob>=0 else -y
def hnf(A):
 # Column HNF using unimodular gcd elimination. Input n×m full row rank.
 A=[r[:]for r in A];n=len(A);m=len(A[0])
 for i in range(n-1,-1,-1):
  p=m-n+i;j=next(j for j in range(p+1)if A[i][j])
  for k in range(n):A[k][p],A[k][j]=A[k][j],A[k][p]
  for j in range(p):
   q=A[i][j]
   if not q:continue
   v=A[i][p];g,x,y=ediv(v,q)
   for k in range(n):
    a,b=A[k][p],A[k][j];A[k][p]=x*a+y*b;A[k][j]=(-q//g)*a+(v//g)*b
   assert A[i][p]==g and A[i][j]==0
  if A[i][p]<0:
   for k in range(n):A[k][p]=-A[k][p]
 H=[row[m-n:]for row in A]
 for i in range(n-1,-1,-1):
  assert H[i][i]>0 and not any(H[i][j]for j in range(i))
  for j in range(i+1,n):
   q=H[i][j]//H[i][i]
   for k in range(i+1):H[k][j]-=q*H[k][i]
 return H
def member(H,z):
 n=len(H);z=list(z)
 for i in range(n-1,-1,-1):
  q,r=divmod(z[i],H[i][i])
  if r:return False
  for k in range(i):z[k]-=q*H[k][i]
 return True
def shape(A,n,m):
 return type(A)is list and len(A)==n and all(type(r)is list and len(r)==m and all(type(x)is int for x in r)for r in A)
def validG(G):
 need(type(G)is list and 1<=len(G)<=3 and shape(G,len(G),len(G)) and G==tr(G),'integral symmetric small Gram required')
 n=len(G);need(all(det([row[:j]for row in G[:j]])>0 for j in range(1,n+1)),'positive definite Gram required')
 d=det(G);J=adj(G);assert mm(G,J)==scalar(eye(n),d)
 return n,d,J
def dual_label_from_fraction(G,numerator,denominator):
 n,d,J=validG(G)
 need(type(numerator)is list and len(numerator)==n and all(type(x)is int for x in numerator)and type(denominator)is int and denominator>0,'exact rational generator required')
 v=mv(G,numerator)
 need(all(x%denominator==0 for x in v),'generator outside dual lattice')
 return [x//denominator for x in v]
def closure(vs,d,n,limit=4096):
 S={tuple([0]*n)}
 for v in vs:
  o=d//gcd(d,*v);need(o<=limit,'generator order exceeds bound')
  S={tuple((a[i]+k*v[i])%d for i in range(n))for a in S for k in range(o)}
  need(len(S)<=limit,'subgroup order exceeds bound')
 return S
def reconstruct(data):
 need(type(data)is dict and set(data)=={'G','labels','even'},'invalid atlas keys')
 G,A,even=data['G'],data['labels'],data['even'];n,d,J=validG(G)
 need(type(even)is bool,'even mode boolean');need(type(A)is list and len(A)==n and type(A[0])is list and 0<=len(A[0])<=6 and shape(A,n,len(A[0])),'invalid dual labels')
 if even:need(all(G[i][i]%2==0 for i in range(n)),'base lattice must be even')
 V=mm(J,A);vs=tr(V);aa=tr(A)
 # Pairing and quadratic-form admission on actual generators.
 for i,a in enumerate(aa):
  for j,b in enumerate(vs):
   need(dot(a,b)%d==0,'non-isotropic discriminant bilinear pairing')
  if even:need(dot(a,vs[i])%(2*d)==0,'non-isotropic even quadratic form')
 vs=[tuple(x%d for x in z)for z in vs]
 S=closure(vs,d,n);h=len(S)
 X=cat(scalar(eye(n),d),V);B=hnf(X)
 assert d**n==abs(det(B))*h
 g=gcd(d,*(abs(x)for row in B for x in row));B=divide(B,g);den=d//g
 C=divide(mm(mm(tr(B),G),B),den*den);dc=det(C)
 assert dc*h*h==d
 if even:assert all(C[i][i]%2==0 for i in range(n))
 # Dual lattice basis B C^-1 / den; exact biorthogonality.
 W=mm(B,adj(C));wd=den*dc;gg=gcd(wd,*(abs(x)for row in W for x in row));W=divide(W,gg);wd//=gg
 assert mm(mm(tr(B),G),W)==scalar(eye(n),den*wd)
 # H-perp represented by integer labels of this full dual basis.
 K=divide(mm(G,W),wd);assert abs(det(K))==h
 # Membership of all original lattice labels and H labels in H-perp.
 P=divide(mm(adj(K),cat(G,A)),det(K));assert abs(det(hnf(P)))==dc
 # Pairing pullback equality in new dual basis versus original discriminant labels:
 # K^T G^-1 K = C^-1 (exact rational, not just modulo 1).
 assert scalar(mm(mm(tr(K),J),K),dc)==scalar(adj(C),d)
 return {'d':d,'h':h,'over_numer':B,'over_den':den,'gram':C,'disc_order':dc,'dual_numer':W,'dual_den':wd,'perp_label_basis':K,'quotient_presentation':P}
