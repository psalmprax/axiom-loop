"""Independent rational numerator long division and certificate replay (does not call rank_classify)."""
import json,hashlib,collections,math
from fractions import Fraction as F
from pathlib import Path
H=Path(__file__).parent

def clean(a):return {k:F(v) for k,v in a.items() if v}
def add(a,b):
 c=dict(a)
 for k,v in b.items():c[k]=c.get(k,0)+v
 return clean(c)
def scale(a,c):return clean({k:v*c for k,v in a.items()})
def mul(a,b):
 q={}
 for i,v in a.items():
  for j,w in b.items():q[i+j]=q.get(i+j,0)+v*w
 return clean(q)
def pmul(A,B):
 C=[{} for _ in range(len(A)+len(B)-1)]
 for i,a in enumerate(A):
  for j,b in enumerate(B):C[i+j]=add(C[i+j],mul(a,b))
 return trim(C)
def padd(A,B):
 return trim([add(A[i] if i<len(A) else {},B[i] if i<len(B) else {}) for i in range(max(len(A),len(B)))])
def trim(A):
 while len(A)>1 and not A[-1]:A.pop()
 return A or [{}]
def pprod(factors):
 A=[{0:F(1)}]
 for B in factors:A=pmul(A,B)
 return A
def eps_num(s):
 # Independent Eulerian numerator recurrence N_{s+1}=z[(1+z)N_s'-s N_s].
 a=[0,1]
 for k in range(1,s):
  b=[0]*(len(a)+1)
  for j,v in enumerate(a):
   if j:b[j]+=j*v
   b[j+1]+=(j-k)*v
  while len(b)>1 and b[-1]==0:b.pop()
  a=b
 return a
def poly_div(num,den):
 A=[dict(x) for x in num];B=trim([dict(x) for x in den]);A=trim(A);lead=B[-1];assert len(lead)==1;m,v=next(iter(lead.items()));assert v==1
 Q=[{} for _ in range(max(1,len(A)-len(B)+1))]
 while len(A)>=len(B) and any(A):
  k=len(A)-len(B);q=clean({i-m:x for i,x in A[-1].items()});Q[k]=q
  for j,b in enumerate(B):A[k+j]=add(A[k+j],scale(mul(q,b),-1))
  assert not A[-1];A=trim(A)
 return trim(Q),A

def rank_check(c):
 roots=c['roots'];g={i:F(v) for i,v in c['g']};s=c['weight'];n=c['rank'];F0=pprod([[{0:F(1)},{u:F(1)}] for u in roots]);d=1
 if s==0:N=pmul(F0,[{},g]);D=[{0:F(1)}]
 else:
  ds={u:pprod([[{0:F(1)},{u:F(1)}]]*s)for u in g};D=pprod(ds.values());N=[{}]
  for u,v in g.items():
   Nu=[{u*j:F(k)*v} if k else {} for j,k in enumerate(eps_num(s))];N=padd(N,pmul(Nu,pprod(ds[z]for z in g if z!=u)))
  N=pmul(F0,N)
 Q,R=poly_div(N,D);ok=not any(R) and len(Q)-1<=n and len(F0)-1<=n
 if c['ring']=='Z':ok=ok and all(v.denominator==1 for v in g.values())
 else:ok=ok and all(not(v.denominator&(v.denominator-1)) for v in g.values())
 if c['invariant_inversion']:ok=ok and all(x==clean({-i:v for i,v in x.items()}) for x in F0+Q)
 if c['kind']!='poly':ok=ok and len(F0)-1==n
 if c['kind']=='su':ok=ok and len(F0)-1==n and F0[-1]=={0:F(1)} and (n>=len(Q) or not Q[n])
 return bool(ok),F0,Q,R

def enc(a):return [[i,str(v)] for i,v in sorted(a.items())]
def prime(n):return n>=2 and all(n%d for d in range(2,math.isqrt(n)+1))
def main():
 cases=json.loads((H/'cases.json').read_text());s=json.loads((H/'summary.json').read_text());assert hashlib.sha256((H/'cases.json').read_bytes()).hexdigest()==s['cases_sha256'];assert [x['id']for x in cases]==list(range(160,320));assert len({json.dumps(x['input'],sort_keys=True)for x in cases})==160
 result=collections.Counter();ranks=0;coeff=0;composition_checks=0
 for row in cases:
  c=row['input'];family=row['family'];st=row['status']
  if family in ('rank-polynomial','determinant','annihilated-ideal'):
   ok,A,Q,R=rank_check(c);assert ok==(st=='pass'),(row['id'],c,ok,st);ranks+=1
   if ok:
    n=c['rank'];E=[[enc(A[j]) if j<len(A) else [],enc(Q[j]) if j<len(Q) else []] for j in range(n+1)];assert E==row['independent']['lambda_coefficients'];coeff+=n+1
  elif family=='tensor':
   a,b=c['first'],c['second'];aa,ba,_,_=rank_check(a);bb,bb0,_,_=rank_check(b);p=row['product'];roots=sorted(i+j for i in a['roots'] for j in b['roots']);assert roots==sorted(p['roots']);ga={i:F(v) for i,v in a['g']};gb={i:F(v) for i,v in b['g']};fa={k:F(v) for k,v in collections.Counter(a['roots']).items()};fb={k:F(v) for k,v in collections.Counter(b['roots']).items()};assert enc(add(mul(ga,fb),mul(fa,gb)))==p['g'];cc,A,Q,R=rank_check(p);assert aa==row['first_admitted'] and bb==row['second_admitted'] and cc==row['product_admitted'];assert st==('pass' if aa and bb else 'counterexample' if cc else 'refused');ranks+=3
  elif family=='composition':
   def verify(m):
    s,t=m['source_weight'],m['target_weight'];a=m['tangent'];h={j:F(v)for j,v in m['epsilon_image']};return all(a*(p-(p**t if t else 0))==0 and scale(h,p**s if s else 0)==scale(clean({j*p:v for j,v in h.items()}),p**t if t else 0)for p in (2,3,5,7,11))
   a,b=c['first'],c['second'];aa=verify(a);bb=verify(b);assert (aa and bb)==(st=='pass');composition_checks+=20
   if aa and bb:
    q=row['composition'];assert verify(q);assert q['exponent']==a['exponent']*b['exponent'];k={j:F(v)for j,v in b['epsilon_image']};h={j*b['exponent']:F(v)for j,v in a['epsilon_image']};assert enc(mul(h,k))==q['epsilon_image'];assert add({0:F(a['exponent']*b['tangent'])},scale(k,a['tangent']))==clean({0:F(q['tangent'])});composition_checks+=10
  elif family=='finite-prime-cutoff':
   q=c['omitted_prime'];assert prime(q) and q>c['checked_bound'];assert c['checked_primes']==[n for n in range(2,c['checked_bound']+1)if prime(n)];v=c['tangent']*(q**c['exceptional_weight']-q);assert v and v==row['independent']['omitted_prime_difference'];assert st=='counterexample'
  elif family=='torsion-lift':
   l=c['modulus'];assert prime(l) and all(pow(x,l,l)==x for x in range(l));v=1-2**(c['weight']-1);assert v!=0 and str(v)==row['independent']['integral_lambda2_coefficient_for_lift_c1'];assert st=='counterexample'
  result[st]+=1
 assert dict(result)==s['statuses'];out={'cases_verified':160,'distinct_inputs':160,'status_counts':dict(result),'independent_rational_long_division_checks':ranks,'exact_serialized_lambda_coefficients_checked':coeff,'composition_Adams_generator_checks':composition_checks,'cases_sha256':s['cases_sha256']};(H/'verification.json').write_text(json.dumps(out,indent=2));print(out)
if __name__=='__main__':main()
