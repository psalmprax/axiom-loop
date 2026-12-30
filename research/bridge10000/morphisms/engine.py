"""Second-order square-zero continuation: ε³=0, uniform weight s, scalar correction C."""
from fractions import Fraction as F
from collections import Counter
from math import factorial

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
def enc(a):return [[i,str(v)] for i,v in sorted(a.items())]
def dec(a):return clean({int(i):F(v) for i,v in a})
def coeff_ok(v,D):
 d=F(v).denominator;return d==1 if D=='Z' else not(d&(d-1))
def inside(p,D):return all(coeff_ok(v,D) for v in p.values())
def kappa(s):return F(factorial(s-1)**2,2*factorial(2*s-1))
def target_ok(c):
 s=c['weight'];C=F(c['C']);D=c['ring'];mode=c['mode']
 if D=='Z[1/2]':return coeff_ok(C,D)
 if mode=='diagonal-adams-only':return C==0
 # Restricted special target family: C=c/2^s, c odd integer, s=1,2,4.
 return s in (1,2,4) and (C*2**s).denominator==1 and int(C*2**s)%2!=0

def inp(roots,g,h,s,C,n,kind='poly',D='Z',mode='special'):
 return {'roots':list(roots),'g':enc(clean(g)),'h':enc(clean(h)),'weight':s,'C':str(F(C)),'rank':n,'kind':kind,'ring':D,'mode':mode}
def classify(c):
 s=c['weight'];C=F(c['C']);r=len(c['roots']);n=c['rank'];m=Counter(c['roots']);g=dec(c['g']);h=dec(c['h']);D=c['ring']
 if not target_ok(c):return False,'invalid target scalar Adams family'
 if not inside(g,D) or not inside(h,D):return False,'input coefficient outside ring'
 if r>n:return False,'base rank overflow'
 if any(m[u]<s for u in g):return False,'first-order pole multiplicity'
 tau={u:h.get(u,0)+C*g.get(u,0)-kappa(s)*g.get(u,0)**2 for u in g.keys()|h.keys()}
 if any(v and m[u]<2*s for u,v in tau.items()):return False,'second-order pole multiplicity'
 if D=='Z' and c['mode']=='diagonal-adams-only' and any(v.numerator%2 for v in g.values()):return False,'integral Newton obstruction (odd first tangent)'
 if c['kind']!='poly' and r!=n:return False,'rank-defective determinant'
 if c['kind']=='su':
  if sum(c['roots']):return False,'determinant monomial not one'
  if s==1 and sum(g.values()):return False,'determinant tangent not zero'
 return True,'admitted by two-level pole, integrality, determinant'

def base_coeffs(roots):
 E=[{0:F(1)}]
 for u in roots:
  E.append({})
  for j in range(len(E)-1,0,-1):E[j]=add(E[j],mul(E[j-1],{u:F(1)}))
 return E

def series(c):
 roots=c['roots'];g=dec(c['g']);h=dec(c['h']);s=c['weight'];C=F(c['C']);n=c['rank'];E=base_coeffs(roots);r=len(roots);d=2*s*len(g.keys()|h.keys());L=max(n+d,r+1,n+1);G=[{}];J=[{}];hh=add(h,scale(g,C))
 for k in range(1,L+1):
  sign=(-1)**(k-1);G.append(scale(dilation(g,k),sign*k**(s-1)));J.append(add(scale(dilation(hh,k),sign*k**(2*s-1)),scale(G[k],-C)))
 for k in range(2,L+1):
  q={}
  # Pair cross terms exactly; diagonal carries 1/2.
  for j in range(1,(k+1)//2):q=add(q,mul(G[j],G[k-j]))
  if k%2==0:q=add(q,scale(mul(G[k//2],G[k//2]),F(1,2)))
  J[k]=add(J[k],q)
 out=[]
 for k in range(L+1):
  f=E[k] if k<len(E) else {};gk={};hk={}
  for j in range(min(k,len(E)-1)+1):gk=add(gk,mul(E[j],G[k-j]));hk=add(hk,mul(E[j],J[k-j]))
  out.append((f,gk,hk))
 return out,d,L

def verify_series(c):
 if not target_ok(c):return {'admitted':False,'reason':'target Adams family refused','witness':{'weight':c['weight'],'C':c['C']},'checked_degree':0}
 if not inside(dec(c['g']),c['ring']) or not inside(dec(c['h']),c['ring']):return {'admitted':False,'reason':'input outside ring','witness':{'g':c['g'],'h':c['h']},'checked_degree':0}
 E,d,L=series(c);n=c['rank'];reason=None;wit=None
 for k in range(n+1,L+1):
  if any(E[k]):reason='nonzero exterior coefficient above rank';wit={'degree':k,'coefficients':[enc(x) for x in E[k]]};break
 if reason is None:
  for k in range(n+1):
   if any(not inside(p,c['ring']) for p in E[k]):reason='nonintegral Newton exterior coefficient';wit={'degree':k,'coefficients':[enc(x) for x in E[k]]};break
 if reason is None and c['kind']!='poly':
  f,g,h=E[n]
  if len(f)!=1 or next(iter(f.values()))!=1:reason='nonunit determinant'
  elif c['kind']=='su' and (f!={0:F(1)} or g or h):reason='determinant not one'
  if reason:wit={'degree':n,'coefficients':[enc(x) for x in E[n]]}
 return {'admitted':reason is None,'reason':reason,'witness':wit,'checked_degree':L,'denominator_degree_bound':d,'lambda_digest_data':[[enc(x) for x in z]for z in E[:n+1]] if reason is None else None}

def tensor(a,b):
 assert (a['weight'],a['C'],a['ring'],a['mode'])==(b['weight'],b['C'],b['ring'],b['mode']);fa=clean(Counter(a['roots']));fb=clean(Counter(b['roots']));g=add(mul(dec(a['g']),fb),mul(fa,dec(b['g'])));h=add(add(mul(dec(a['h']),fb),mul(fa,dec(b['h']))),mul(dec(a['g']),dec(b['g'])));kind='su' if a['kind']==b['kind']=='su' else 'gl' if a['kind']!='poly' and b['kind']!='poly' else 'poly';return inp([i+j for i in a['roots'] for j in b['roots']],g,h,a['weight'],F(a['C']),a['rank']*b['rank'],kind,a['ring'],a['mode'])
