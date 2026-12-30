"""Independent rational numerator long division at both nilpotent orders; no engine imports."""
import json,hashlib,collections,math,time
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
def trim(A):
 while len(A)>1 and not A[-1]:A.pop()
 return A or [{}]
def pmul(A,B):
 C=[{}for _ in range(len(A)+len(B)-1)]
 for i,a in enumerate(A):
  if not a:continue
  for j,b in enumerate(B):
   if b:C[i+j]=add(C[i+j],mul(a,b))
 return trim(C)
def padd(A,B):return trim([add(A[i]if i<len(A)else{},B[i]if i<len(B)else{})for i in range(max(len(A),len(B)))])
def pscale(A,c):return trim([scale(x,c)for x in A])
def prod(A):
 C=[{0:F(1)}]
 for B in A:C=pmul(C,B)
 return C

def numerator(s):
 # Independent Eulerian recurrence rather than formal-series convolution.
 a=[0,1]
 for k in range(1,s):
  b=[0]*(len(a)+1)
  for j,v in enumerate(a):
   if j:b[j]+=j*v
   b[j+1]+=(j-k)*v
  while len(b)>1 and not b[-1]:b.pop()
  a=b
 return a

def divide(A,B):
 A=trim([dict(x)for x in A]);B=trim([dict(x)for x in B]);lead=B[-1];assert len(lead)==1;m,v=next(iter(lead.items()));assert v==1;Q=[{}for _ in range(max(1,len(A)-len(B)+1))]
 while len(A)>=len(B) and any(A):
  k=len(A)-len(B);q=clean({i-m:x for i,x in A[-1].items()});Q[k]=q
  for j,b in enumerate(B):A[k+j]=add(A[k+j],scale(mul(q,b),-1))
  assert not A[-1];A=trim(A)
 return trim(Q),A

def v2(n):
 v=0
 while n%2==0 and n:n//=2;v+=1
 return v

def inring(p,D):return all(x.denominator==1 if D=='Z' else not(x.denominator&(x.denominator-1))for x in p.values())
def enc(p):return [[u,str(v)]for u,v in sorted(p.items())]
def target(c):
 D=c['ring'];s=c['weight'];C=F(c['C']);mode=c['mode']
 if D=='Z[1/2]':return inring({0:C},D)
 if mode=='diagonal-adams-only':return C==0
 # Same family but independently test p2 and p3 congruence, not the weight list.
 b2=C*2**s*(2**s-1);b3=C*3**s*(3**s-1)
 return b2.denominator==b3.denominator==1 and b2.numerator%2==1 and b3.numerator%3==0

def rational(c):
 s=c['weight'];C=F(c['C']);g={u:F(v)for u,v in c['g']};h={u:F(v)for u,v in c['h']};n=c['rank'];D=c['ring']
 if not target(c) or not(inring(g,D) and inring(h,D)):return False,None,None,None,False
 base=prod([[{0:F(1)},{u:F(1)}]for u in c['roots']]);S=sorted(set(g)|set(h));ds={u:prod([[{0:F(1)},{u:F(1)}]]*s)for u in S};den=prod(ds.values());den2=pmul(den,den);N=[{}];M=[{}];n1=numerator(s);n2=numerator(2*s)
 for u in S:
  if g.get(u,0):N=padd(N,pmul([{j*u:F(k)*g[u]}if k else {}for j,k in enumerate(n1)],prod(ds[v]for v in S if v!=u)))
  h0=h.get(u,0)+C*g.get(u,0)
  if h0:M=padd(M,pmul([{j*u:F(k)*h0}if k else {}for j,k in enumerate(n2)],prod(pmul(ds[v],ds[v])for v in S if v!=u)))
 J=padd(padd(M,pscale(pmul(N,N),F(1,2))),pscale(pmul(N,den),-C));G,R1=divide(pmul(base,N),den);Q,R2=divide(pmul(base,J),den2)
 ok=not any(R1) and not any(R2) and max(len(base),len(G),len(Q))-1<=n
 rational_ok=ok
 ok=ok and all(inring(x,D)for x in base+G+Q)
 if c['kind']!='poly':ok=ok and len(base)-1==n
 if c['kind']=='su':ok=ok and len(base)-1==n and base[n]=={0:F(1)} and (n>=len(G) or not G[n]) and (n>=len(Q) or not Q[n])
 return bool(ok),base,G,Q,rational_ok

def main():
 start=time.perf_counter();cases=json.loads((H/'cases.json').read_text());summary=json.loads((H/'summary.json').read_text());assert hashlib.sha256((H/'cases.json').read_bytes()).hexdigest()==summary['cases_sha256'];assert [x['id']for x in cases]==list(range(1600,3200));assert len({json.dumps(x['input'],sort_keys=True)for x in cases})==1600
 stats=collections.Counter();divs=0;validcoeff=0;no_integral=0;target_proofs=0;rational_newton=0;rank_inputs=0;first_order_admitted_obstructions=0
 def chk(c):
  nonlocal divs,rank_inputs
  rank_inputs+=1;q=rational(c);divs+=int(q[1]is not None)*2;return q
 for row in cases:
  c=row['input'];family=row['family'];st=row['status']
  if family=='target-lift':
   s=c['weight'];C=F(c['C']);D=c['ring'];b2=C*2**s*(2**s-1);b3=C*3**s*(3**s-1);ok=D=='Z[1/2]' or (b2.denominator==b3.denominator==1 and b2.numerator%2==1 and b3.numerator%3==0);assert ok==(st=='pass');assert v2(3**s-1)==row['independent']['v2_3s_minus_1'];target_proofs+=1;continue_stats=False
  elif family=='tensor':
   a,b=c['first'],c['second'];aa,*_=chk(a);bb,*_=chk(b);t=row['product'];cc,*_=chk(t);roots=sorted(i+j for i in a['roots']for j in b['roots']);assert roots==sorted(t['roots']);fa=collections.Counter(a['roots']);fb=collections.Counter(b['roots']);g={u:F(v)for u,v in a['g']};h={u:F(v)for u,v in a['h']};g2={u:F(v)for u,v in b['g']};h2={u:F(v)for u,v in b['h']};assert enc(add(mul(g,fb),mul(fa,g2)))==t['g'];assert enc(add(add(mul(h,fb),mul(fa,h2)),mul(g,g2)))==t['h'];assert (aa,bb,cc)==(row['first_admitted'],row['second_admitted'],row['product_admitted']);assert st==('pass' if aa and bb else 'counterexample' if cc else 'refused')
  else:
   ok,A,G,Q,rat=chk(c);assert ok==(st=='pass'),(row['id'],c,st,ok);n=c['rank']
   if ok:
    E=[[enc(A[j])if j<len(A)else[],enc(G[j])if j<len(G)else[],enc(Q[j])if j<len(Q)else[]]for j in range(n+1)];assert E==row['independent']['lambda_digest_data'];validcoeff+=n+1
   if family=='diagonal-newton' and st=='counterexample':assert rat and not ok;rational_newton+=1
   if row.get('forced_integral_second_order_lift_obstruction'):
    no_integral+=1;s=c['weight'];m=collections.Counter(c['roots']);g={u:F(v)for u,v in c['g']};r=len(c['roots']);n=c['rank'];first=r<=n and all(m[u]>=s for u in g) and inring(g,c['ring']) and (c['kind']=='poly' or r==n) and (c['kind']!='su' or (sum(c['roots'])==0 and (s!=1 or sum(g.values())==0)))
    if first:first_order_admitted_obstructions+=1
  stats[st]+=1
 assert dict(stats)==summary['statuses'];r={'cases_verified':1600,'distinct_inputs':1600,'statuses':dict(stats),'independent_rank_inputs':rank_inputs,'rational_long_division_checks':divs,'exact_serialized_lambda_coefficients_checked':validcoeff,'target_valuation_congruence_checks':target_proofs,'genuine_diagonal_Newton_counterexamples':rational_newton,'local_forced_tangent_obstruction_cases':no_integral,'first_order_rank_admissible_but_forced_second_order_coefficient_outside_ring':first_order_admitted_obstructions,'seconds':time.perf_counter()-start,'cases_sha256':summary['cases_sha256']};(H/'verification.json').write_text(json.dumps(r,indent=2));print(r)
if __name__=='__main__':main()
