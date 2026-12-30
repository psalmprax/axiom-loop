"""Independent exact serialized-case checker. No imports from generator.
Small direct integer/rational graph, observation, chart and interpolation oracles."""
import gzip,json,hashlib,time,collections,itertools,copy
from pathlib import Path
from math import gcd
D=Path(__file__).parent

def check_diff(r):
 d=r['input'];n=d['n'];es=d['intervals']
 if r['status']=='refused':
  _,_,l,h=es[r['bad_edge']];assert l>h;return
 # Convert each interval x_v-x_u in [l,h] into directed upper bounds.
 # Independent all-pairs Floyd-Warshall negative-cycle feasibility.
 INF=10**30;A=[[0 if u==v else INF for v in range(n)]for u in range(n)]
 for u,v,l,h in es:
  assert l<=h
  A[u][v]=min(A[u][v],h);A[v][u]=min(A[v][u],-l)
 if r['status']=='counterexample':
  # Every pair can satisfy its direct constraints, no length-two
  # negative cycle; longer certificate cycle is strictly inconsistent.
  assert all(A[u][v]+A[v][u]>=0 for u in range(n)for v in range(n))
  path=r['negative_cycle'];assert path[0]==path[-1]
  assert sum(A[u][v]for u,v in zip(path,path[1:]))==r['upper_sum']<0
 for k in range(n):
  ak=A[k]
  for u in range(n):
   z=A[u][k]
   if z==INF:continue
   au=A[u]
   for v in range(n):
    w=z+ak[v]
    if w<au[v]:au[v]=w
 feasible=all(A[u][u]>=0 for u in range(n))
 if r['status']=='pass':
  p=r['potential'];assert feasible and len(p)==n and all(l<=p[v]-p[u]<=h for u,v,l,h in es)
 else:assert not feasible

def check_markov(r):
 d=r['input'];P,Q=d['P'],d['Q'];D0,E=d['D'],d['E'];lab=d['partition']
 if r['status']=='refused':
  name,a,b,v=r['negative_entry'];assert d[name][a][b]==v<0;return
 assert all(sum(x)==D0 and min(x)>=0 for x in P)and all(sum(x)==E and min(x)>=0 for x in Q)
 # Compute actual two-step path probability numerator from each
 # point-state to each block, not generator's matrix product.
 p=[[sum(P[i][k]for k in range(4)if lab[k]==j)for j in range(2)]for i in range(4)]
 q=[[sum(Q[i][k]for k in range(4)if lab[k]==j)for j in range(2)]for i in range(4)]
 h=[[sum(P[i][k]*Q[k][v]for k in range(4)for v in range(4)if lab[v]==j)for j in range(2)]for i in range(4)]
 if r['status']=='pass':
  assert p[0]==p[1]and p[2]==p[3]and q[0]==q[1]and q[2]==q[3]
  assert r['quotients']==[p[0],p[2],q[0],q[2]]
  R=r['composite_quotient'];assert h==[R[0],R[0],R[1],R[1]]
  assert r['composite_denominator']==D0*E
  for a in range(2):
   for b in range(2):assert R[a][b]==sum(r['quotients'][a][k]*r['quotients'][k+2][b]for k in range(2))
 else:
  a,b=r['initial_point_states'];assert lab[a]==lab[b]
  assert [h[a],h[b]]==r['terminal_aggregates']
  if 'intermediate_aggregates'in r:
   assert [p[a],p[b]]==r['intermediate_aggregates']and p[a]!=p[b] and len({tuple(x)for x in h})==1
  else:assert p[0]==p[1]and p[2]==p[3]and h[a]!=h[b]

def effect(K):
 # Direct column-Gram expression (not matrix product).
 return [sum(A[2*r+i]*A[2*r+j]for A in K for r in range(2))for i in range(2)for j in range(2)]
def check_instrument(r):
 d=r['input']
 if r['status']=='refused':
  K=d['instrument'];den=d['denominator'];e0,e1=effect(K[0]),effect(K[1]);res=[x+y-(den*den if j in(0,3)else 0)for j,(x,y)in enumerate(zip(e0,e1))]
  assert any(res)and res==r['completeness_residual'];return
 K,L=d['K'],d['L'];a=d['den_K'];b=d['den_L'];aa=a*a;bb=b*b
 E=[effect(g)for g in K];F=[effect(g)for g in L]
 assert [x+y for x,y in zip(*E)]==[aa,0,0,aa]and [x+y for x,y in zip(*F)]==[bb,0,0,bb]
 assert all(x*bb==y*aa for e,f in zip(E,F)for x,y in zip(e,f))and r['effects_equal']
 if r['status']=='pass':
  # Direct vectorized superoperator coefficient for every matrix unit and
  # output entry, covers full complex-linear domain (real Kraus here).
  for o in range(2):
   for i in range(2):
    for j in range(2):
     for p in range(2):
      for q in range(2):
       x=sum(A[2*p+i]*A[2*q+j]for A in K[o]);y=sum(B[2*p+i]*B[2*q+j]for B in L[o]);assert x*bb==y*aa
  assert r['matrix_units_checked']==8 and r['complete']
 else:
  o=r['outcome'];v=r['input_state'];w=r['future_projector_vector'];nums=[]
  # Independent density entries and projector contraction, scaled by norm.
  normv=sum(x*x for x in v);normw=sum(x*x for x in w)
  for G,den in ((K,a),(L,b)):
   # After outcome state covariance from each Kraus action.
   rho=[[sum(A[2*p+i]*v[i]*v[j]*A[2*q+j]for A in G[o]for i in range(2)for j in range(2))for q in range(2)]for p in range(2)]
   n=sum(w[p]*rho[p][q]*w[q]for p in range(2)for q in range(2));d0=den*den*normv*normw;g=gcd(n,d0);nums.append([n//g,d0//g])
  assert nums==r['joint_future_probabilities']and nums[0]!=nums[1]

def point(T,p):
 a,b,c,d=T;x,y=p
 return [x+a,y+(b*x+c)*x+d]
def check_chart(r):
 d=r['input']
 if r['status']=='refused':
  p=d['witness'];y=point(d['T'],p);assert y==r['mapped_point']and d['source_x_domain'][0]<=p[0]<=d['source_x_domain'][1]and not(d['target_x_domain'][0]<=y[0]<=d['target_x_domain'][1]);return
 ts=d['transitions'];iv=r['transition_inverses'];L=r['loop_coefficients']
 # Each triangular coordinate transition has degree2 in x and is affine
 # in y. Three x values, two y values, certify full map equality.
 for p in ([x,y]for x in(-2,0,3)for y in(0,1)):
  for k,T in enumerate(ts):
   assert point(iv[k],point(T,p))==p and point(T,point(iv[k],p))==p
   if 'charts'in d:
    g=d['charts'];assert point(g[(k+1)%3],point(T,p))==point(g[k],p)
  x=p[:];tangent=0
  for T in ts:
   tangent+=2*T[1]*x[0]+T[2];x=point(T,x)
  assert x==point(L,p)and tangent==2*L[1]*p[0]+L[2]
 if r['status']=='pass':assert L==[0,0,0,0]
 else:
  assert L[0]==L[1]==L[2]==0 and L[3]!=0
  w=r['witness'];x=w[:]
  for T in ts:x=point(T,x)
  assert x==r['mapped_point']!=w and x[0]**2+x[1]-w[0]**2-w[1]==r['scalar_difference']!=0

def check_flow(r):
 d=r['input'];n=d['n'];es=d['edges'];b=d['source']
 if r['status']=='refused':
  u,v,l,h=es[r['bad_edge']];assert l>h;return
 assert sum(b)==0
 # Shift lower bounds and solve exact integral max flow with supersource
 # and supersink. Independent from source's feasibility/explicit cut.
 C=[[0]*(n+2)for _ in range(n+2)];bb=b[:];s=n;t=n+1
 for u,v,l,h in es:
  assert l<=h;C[u][v]+=h-l;bb[u]-=l;bb[v]+=l
 total=0
 for u,x in enumerate(bb):
  if x>0:C[s][u]+=x;total+=x
  elif x<0:C[u][t]+=-x
 sent=0
 while True:
  pred=[-1]*(n+2);pred[s]=s;queue=[s]
  for u in queue:
   for v,c in enumerate(C[u]):
    if c>0 and pred[v]<0:pred[v]=u;queue.append(v)
   if pred[t]>=0:break
  if pred[t]<0:break
  u=t;cap=total+1
  while u!=s:v=pred[u];cap=min(cap,C[v][u]);u=v
  u=t
  while u!=s:v=pred[u];C[v][u]-=cap;C[u][v]+=cap;u=v
  sent+=cap
 feasible=sent==total
 if r['status']=='pass':
  assert feasible;f=r['feasible_flux'];assert len(f)==len(es);v=[0]*n
  for (x,y,l,h),z in zip(es,f):
   assert l<=z<=h;v[x]+=z;v[y]-=z
  assert v==b
 else:
  assert not feasible
  def cut(U):
   lo=hi=0
   for u,v,l,h in es:
    if u in U and v not in U:lo+=l;hi+=h
    elif v in U and u not in U:lo-=h;hi-=l
   return lo,sum(b[u]for u in U),hi
  assert all(l<=x<=h for l,x,h in (cut({k})for k in range(n)))
  lo,x,hi=cut(set(r['cut']));assert [lo,hi]==r['cut_interval']and x==r['required_flux']>hi

def check_poly(r):
 d=r['input'];ts=d['nodes'];ms=d['magnitudes']
 if r['status']=='refused':
  z=r['duplicate_node'];vals=[m for t,m in zip(ts,ms)if t==z]
  assert len(set(vals))>=2 and vals[-2:]==r['inconsistent_values'];return
 def val(A,t):return (A[0]*t+A[1])*t+A[2]
 if r['status']=='pass':
  # Independent Newton forward differences of signed first three readings.
  assert ts[:3]==[0,1,2]and len(set(ts))==5 and all(m>=0 for m in ms)
  feasible=set()
  for signs in itertools.product((-1,1),repeat=3):
   y=[s*m for s,m in zip(signs,ms)]
   if y[0]<=0:continue
   a=y[1]-y[0];b=y[2]-2*y[1]+y[0]
   def newton(t):return 2*y[0]+2*a*t+b*t*(t-1)
   if all(abs(newton(t))==2*m for t,m in zip(ts,ms)):
    # Recover coefficients by independent evaluation at -1,0,1.
    z0=newton(0);z1=newton(1);zm=newton(-1)
    feasible.add(((z1+zm-2*z0)//2,(z1-zm)//2,z0))
  assert feasible=={tuple(r['unique_doubled_coefficients'])} and r['feasible_candidates']==1
 else:
  A,B=r['candidate_doubled_coefficients'];assert A!=B and A!=[-x for x in B]and val(A,0)>0 and val(B,0)>0
  assert all(abs(val(C,t))==2*m for C in (A,B)for t,m in zip(ts,ms))
  w=[val(A,d['heldout']),val(B,d['heldout'])]
  assert w==r['heldout_doubled_values']and abs(w[0])!=abs(w[1])
FUN={'simultaneous-difference-constraints':check_diff,'composed-markov-observation':check_markov,'instrument-observation-equivalence':check_instrument,'nonlinear-chart-anchor':check_chart,'pde-capacity-cut':check_flow,'polynomial-magnitude-identifiability':check_poly}
def main():
 start=time.monotonic();counts=collections.Counter();seen=set();first={};expected=820000;tmp=D/'independent-receipt.jsonl.gz.tmp'
 with gzip.open(D/'cases.jsonl.gz','rt',encoding='utf-8')as f,gzip.open(tmp,'wt',compresslevel=3,encoding='utf-8')as out:
  for line in f:
   r=json.loads(line);assert r['id']==expected;expected+=1
   b=hashlib.sha256(json.dumps(r['input'],sort_keys=True,separators=(',',':')).encode()).digest()
   assert b.hex()==r['input_sha256'] and b not in seen;seen.add(b)
   try:FUN[r['family']](r)
   except Exception as e:print('FAILED',r['id'],repr(e),flush=True);raise
   counts[r['status']]+=1
   out.write(json.dumps([r['id'],r['status'],r['input_sha256']],separators=(',',':'))+'\n')
   if r['status']=='pass' and r['family']not in first:first[r['family']]=r
   if expected%30000==20000 and (expected-820000)%30000==0:print('checked',expected-1,round(time.monotonic()-start,2),flush=True)
 assert expected==1000000 and len(seen)==180000
 mutations={'simultaneous-difference-constraints':('potential',0),'composed-markov-observation':('composite_denominator',None),'instrument-observation-equivalence':('matrix_units_checked',None),'nonlinear-chart-anchor':('loop_coefficients',3),'pde-capacity-cut':('feasible_flux',0),'polynomial-magnitude-identifiability':('unique_doubled_coefficients',0)}
 rejected=[]
 for fam,(field,idx)in mutations.items():
  r=copy.deepcopy(first[fam])
  if idx is None:r[field]+=1
  else:r[field][idx]+=10**9
  try:FUN[fam](r)
  except (AssertionError,ValueError):rejected.append(dict(family=fam,id=r['id'],field=field,rejected=True))
  else:raise AssertionError('tamper accepted '+fam)
 tmp.replace(D/'independent-receipt.jsonl.gz')
 (D/'independent-summary.json').write_text(json.dumps(dict(verified=len(seen),unique_inputs=len(seen),status=counts,all_exact=True,tamper_rejected=rejected,seconds=time.monotonic()-start),indent=2)+'\n')
 print('verified',len(seen),counts,'tamper refusals',len(rejected),flush=True)
if __name__=='__main__':main()
