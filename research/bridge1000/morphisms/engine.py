"""Square-zero morphism admission (rank characters) and independent exact Laurent/Adams checks.
Coefficient rings Z and Z[1/2] represented by Fraction; exponent lattice Z.
"""
from fractions import Fraction as F
from collections import Counter
from functools import reduce
import itertools,math

def clean(a):return {int(k):F(v) for k,v in a.items() if v}
def add(a,b):
 c=dict(a)
 for i,v in b.items():c[i]=c.get(i,0)+v
 return clean(c)
def scale(a,c):return clean({i:v*c for i,v in a.items()})
def mul(a,b):
 c={}
 for i,v in a.items():
  for j,w in b.items():c[i+j]=c.get(i+j,0)+v*w
 return clean(c)
def dilation(a,k):return clean({i*k:v for i,v in a.items()})
def subst(a,k):
 c={}
 for i,v in a.items():c[i*k]=c.get(i*k,0)+v
 return clean(c)
def enc(a):return [[i,str(v)] for i,v in sorted(a.items())]
def dec(a):return clean({int(i):F(v) for i,v in a})
def plus(A,B):return add(A[0],B[0]),add(A[1],B[1])
def times(A,B):return mul(A[0],B[0]),add(mul(A[0],B[1]),mul(A[1],B[0]))
def scalar(A,c):return scale(A[0],c),scale(A[1],c)
def zero():return {},{}
def one():return {0:F(1)},{}
def adams(A,k,s):return dilation(A[0],k),scale(dilation(A[1],k),1 if k==1 else (0 if s==0 else k**s))
def admissible_coeff(p,ring):
 for v in p.values():
  if ring=='Z' and v.denominator!=1:return False
  if ring=='Z[1/2]' and v.denominator&(v.denominator-1):return False
 return True

def rank_input(roots,g,s,n,kind='poly',ring='Z',invariant=False):
 return {'roots':list(roots),'g':enc(clean(g)),'weight':s,'rank':n,'kind':kind,'ring':ring,'invariant_inversion':invariant}
def rank_classify(c):
 roots=c['roots'];r=len(roots);m=Counter(roots);g=dec(c['g']);s=c['weight'];n=c['rank'];kind=c['kind']
 if not admissible_coeff(g,c['ring']):return False,'coefficient outside ring'
 if c['invariant_inversion'] and (m!=Counter(-k for k in roots) or g!=clean({-k:v for k,v in g.items()})):return False,'not invariant'
 if r>n:return False,'rank overflow (base)'
 if s==0:
  if r==n and g:return False,'annihilated-ideal lift needs spare rank'
 elif any(m[u]<s for u in g):return False,'support multiplicity below pole order'
 if kind!='poly' and r!=n:return False,'determinant not a unit (rank defect)'
 if kind=='su':
  if sum(roots)!=0:return False,'determinant monomial not one'
  if s==1 and sum(g.values(),F(0))!=0:return False,'determinant tangent not zero'
 return True,'admitted by exact multiplicity and determinant criterion'

# Independent formal series (no support/multiplicity classification used).
def base_coeffs(roots):
 E=[{0:F(1)}]
 for u in roots:
  E.append({})
  for j in range(len(E)-1,0,-1):E[j]=add(E[j],mul(E[j-1],{u:F(1)}))
 return E

def finite_series(c):
 roots=c['roots'];r=len(roots);g=dec(c['g']);s=c['weight'];n=c['rank'];E=base_coeffs(roots)
 # Common denominator of perturbation has degree d=s|supp(g)|. For s=0,
 # numerator is F0*g*t and no denominator; include r+1. If all coefficients
 # from n+1 through n+d vanish, recurrence forces every later one to vanish.
 d=s*len(g) if s else 0;L=max(n+d,r+1,n+1);J=[]
 for j in range(L+1):
  base=E[j] if j<len(E) else {};eps={}
  for k in range(1,j+1):
   if j-k>=len(E):continue
   if s==0 and k!=1:continue
   c0=(-1)**(k-1)*(k**(s-1) if s else 1);eps=add(eps,scale(mul(E[j-k],dilation(g,k)),c0))
  J.append((base,eps))
 return J,d,L

def newton_power(E,K):
 n=len(E)-1;P=[zero()]
 for k in range(1,K+1):
  q=zero()
  for j in range(1,min(n,k-1)+1):q=plus(q,scalar(times(E[j],P[k-j]),(-1)**(j-1)))
  if k<=n:q=plus(q,scalar(E[k],(-1)**(k-1)*k))
  P.append(q)
 return P

def check_adams(E,s,primes=(2,3,5,7)):
 n=len(E)-1;P=newton_power(E,max(primes)*n if n else 1);checks=0
 for p in primes:
  e=[one()]
  for j in range(1,n+1):
   q=zero()
   for i in range(1,j+1):q=plus(q,scalar(times(e[j-i],P[p*i]),(-1)**(i-1)))
   e.append(scalar(q,F(1,j)));assert e[j]==adams(E[j],p,s),(p,j,e[j],adams(E[j],p,s));checks+=1
 return checks

def verify_rank(c,check=True):
 J,d,L=finite_series(c);n=c['rank'];g=dec(c['g']);roots=c['roots'];kind=c['kind'];s=c['weight'];reason=None;wit=None
 if not admissible_coeff(g,c['ring']):reason='coefficient outside ring';wit={'g':enc(g)}
 if reason is None and c['invariant_inversion']:
  # Explicitly compare coefficients under involution on all finite series
  # rather than relying on root multiplicity criterion.
  for j,(A,B) in enumerate(J):
   if A!=clean({-k:v for k,v in A.items()}) or B!=clean({-k:v for k,v in B.items()}):reason='not invariant';wit={'degree':j,'base':enc(A),'epsilon':enc(B)};break
 if reason is None:
  for j in range(n+1,L+1):
   if J[j] != zero():reason='nonzero exterior coefficient above rank';wit={'degree':j,'base':enc(J[j][0]),'epsilon':enc(J[j][1])};break
 if reason is None and kind!='poly':
  A,B=J[n]
  if len(A)!=1 or next(iter(A.values())) not in (F(1),F(-1)):reason='nonunit determinant';wit={'base':enc(A),'epsilon':enc(B)}
  elif kind=='su' and (A!={0:F(1)} or B):reason='determinant not one';wit={'base':enc(A),'epsilon':enc(B)}
 admitted=reason is None;checks=check_adams(J[:n+1],s) if admitted and check else 0
 return {'admitted':admitted,'check':'exact finite series + denominator recurrence bound','denominator_degree_bound':d,'series_degree_checked':L,'finite_Adams_generator_checks':checks,'reason':reason,'witness':wit,'lambda_coefficients':[[enc(A),enc(B)] for A,B in J[:n+1]] if admitted else None}

def map_input(s,t,m,a,h):return {'source_weight':s,'target_weight':t,'exponent':m,'tangent':a,'epsilon_image':enc(clean(h))}
def map_classify(c):
 s,t,a,h=c['source_weight'],c['target_weight'],c['tangent'],dec(c['epsilon_image'])
 return (a==0 or t==1) and (not h or (s==t and (s==0 or all(k==0 for k in h))))
def map_verify(c):
 s,t,m,a,h=c['source_weight'],c['target_weight'],c['exponent'],c['tangent'],dec(c['epsilon_image']);w=[]
 for p in (2,3,5,7,11):
  sp=0 if s==0 else p**s;tp=0 if t==0 else p**t
  A=clean({m*p:F(a*tp-p*a)});B=add(scale(dilation(h,p),tp),scale(h,-sp))
  if A or B:w.append({'prime':p,'unit_generator_difference':enc(A),'epsilon_generator_difference':enc(B)})
 return {'admitted':not w,'checks':10,'witnesses':w}
def map_apply(A,c):
 m,a,h=c['exponent'],c['tangent'],dec(c['epsilon_image']);f,g=A;deriv=clean({j:j*v for j,v in f.items()});return subst(f,m),add(scale(subst(deriv,m),a),mul(subst(g,m),h))
def compose_map(a,b):
 assert a['target_weight']==b['source_weight'];m=a['exponent'];n=b['exponent'];h=dec(a['epsilon_image']);k=dec(b['epsilon_image']);t=add({0:F(m*b['tangent'])},scale(k,a['tangent']));assert all(j==0 for j in t);aa=int(t.get(0,0));return map_input(a['source_weight'],b['target_weight'],m*n,aa,mul(subst(h,n),k))
def tensor_input(a,b):
 assert a['weight']==b['weight'] and a['ring']==b['ring'];ar=a['roots'];br=b['roots'];fa=clean(Counter(ar));fb=clean(Counter(br));g=add(mul(fa,dec(b['g'])),mul(dec(a['g']),fb));kind='su' if a['kind']==b['kind']=='su' else 'gl' if a['kind']!='poly' and b['kind']!='poly' else 'poly';return rank_input([i+j for i in ar for j in br],g,a['weight'],a['rank']*b['rank'],kind,a['ring'],a['invariant_inversion'] and b['invariant_inversion'])
