"""Independent serialized-case verifier; imports exact arithmetic substrate,
not generation/search. Replays state/coordinate maps, exact conservation,
stochastic dynamics, domains and witness predicates."""
import json,hashlib,collections,copy,time
from pathlib import Path
from exact import *
D=Path(__file__).parent
def check_piola(r):
 d=r['input'];X,Y=punpack(d['X']),punpack(d['Y'])
 Xu,Xv,Yu,Yv=pd(X,0),pd(X,1),pd(Y,0),pd(Y,1)
 det=pa(pm(Xu,Yv),ps(pm(Xv,Yu),-1))
 if r['status']=='refused':
  u,v=ff(r['singular_point']);w=ff(r['null_direction'])
  assert 0<u<1 and 0<v<1 and pe(det,u,v)==0 and any(w)
  assert pe(Xu,u,v)*w[0]+pe(Xv,u,v)*w[1]==pe(Yu,u,v)*w[0]+pe(Yv,u,v)*w[1]==0
  return
 P,Q=punpack(d['physical_Fx']),punpack(d['physical_Fy']);P0,Q0=pc(P,X,Y),pc(Q,X,Y)
 # Independent physical coefficient derivative and actual oriented boundary
 # integral, applying line parametrization rather than the stored Piola flux.
 Dphys=pa(pd(P,0),pd(Q,1));integrand=pm(det,pc(Dphys,X,Y))
 PU=pa(pm(P0,Yu),ps(pm(Q0,Xu),-1));PV=pa(pm(P0,Yv),ps(pm(Q0,Xv),-1))
 edges=[edge(PU,1,0),edge(PV,0,1),-edge(PU,1,1),-edge(PV,0,0)]
 assert edges==ff(r['boundary_flux'])and sum(edges)==integral(integrand)
 if r['status']=='pass':
  A,B=punpack(r['reference_Fu']),punpack(r['reference_Fv'])
  # Verify transported vector by independently multiplying full Jacobian,
  # not relying on same explicit adjugate formula.
  assert pa(pm(Xu,A),pm(Xv,B))==pm(det,P0)
  assert pa(pm(Yu,A),pm(Yv,B))==pm(det,Q0)
  assert pa(pd(A,0),pd(B,1))==integrand==punpack(r['divergence'])
  assert det==punpack(r['determinant']) and edges==ff(r['direct_physical_boundary_flux']) and sum(edges)==F(r['volume_integral'])
 else:
  u,v=ff(r['witness']);x,y=pe(X,u,v),pe(Y,u,v)
  physical=pe(det,u,v)*pe(Dphys,x,y)
  # Chain rule of wrong flux: d_u(Yv*P0)+d_v(Xu*Q0).
  p=pe(P,x,y);q=pe(Q,x,y);xu,xv,yu,yv=(pe(z,u,v)for z in(Xu,Xv,Yu,Yv))
  wrong=pe(pd(Yv,0),u,v)*p+yv*(pe(pd(P,0),x,y)*xu+pe(pd(P,1),x,y)*yu)+pe(pd(Xu,1),u,v)*q+xu*(pe(pd(Q,0),x,y)*xv+pe(pd(Q,1),x,y)*yv)
  assert physical==F(r['correct_divergence']) and wrong==F(r['wrong_divergence']) and wrong-physical==F(r['gap'])!=0

def check_density(r):
 d=r['input'];C=munpack(d['C']);vs=[vu(v)for v in d['physical_vectors']]
 if r['status']=='refused':
  k=vu(r['kernel']);assert any(k)and mv(C,k)==[z(),z()];return
 rho,norm=density(vs);K0=None
 G=mm(adj(C),C);X=minv2(C);assert mm(C,X)==ident(2)
 Ps=[munpack(p)for p in d['kraus']]
 # Euclidean physical trace-preserving Kraus sum, exact complete positivity
 # follows from explicit Kraus form (no generalized map blind assumption).
 assert ma(mm(adj(Ps[0]),Ps[0]),mm(adj(Ps[1]),Ps[1]))==ident(2)
 As=[mm(mm(X,p),C)for p in Ps]
 O=munpack(d['observable']);assert O==adj(O)
 if r['status']=='pass':
  K=munpack(r['density']);K2=munpack(r['mapped_output']);assert G==munpack(r['G'])and As==[munpack(p)for p in r['coordinate_kraus']]
  assert mm(mm(C,K),adj(C))==rho
  # Independent physical channel by constructing all output vectors,
  # rather than multiplying candidate density through stored coordinate Kraus.
  ys=[mv(p,v)for p in Ps for v in vs];physical,_=density(ys)
  assert sum(x.norm()for v in ys for x in v)==norm
  assert mm(mm(C,K2),adj(C))==physical
  # Weighted TP is the sum of column G-inner products.
  tp=[[sum(ip([A[k][a]for k in range(2)],mv(G,[A[k][b]for k in range(2)]))for A in As)for b in range(2)]for a in range(2)]
  assert tp==G
  ex=sum(ip(v,mv(O,v))for v in ys)/norm
  assert ex==zunpack(r['expectation'])==zunpack(r['direct_branch_expectation'])and tr(mm(G,K2))==zunpack(r['metric_trace'])==z(1)
 else:
  # Calculate naive trace by pure-vector squared Euclidean norm (not
  # candidate covariance) and Euclidean Kraus column overlap directly.
  W=[mv(X,v)for v in vs];naive=z(sum(x.norm()for w in W for x in w)/norm)
  eucl=[[sum(ip([A[k][a]for k in range(2)],[A[k][b]for k in range(2)])for A in As)for b in range(2)]for a in range(2)]
  assert naive==zunpack(r['naive_trace'])!=z(1) and eucl==munpack(r['naive_tp'])!=ident(2)
  assert G==munpack(r['correct_tp'])and zunpack(r['correct_trace'])==z(1)
  ex=sum(ip(w,mv(O,w))for P in Ps for v in vs for w in [mv(P,v)])/norm
  assert ex==zunpack(r['expectation'])

def check_bipartite(r):
 d=r['input']
 if r['status']=='refused':
  C=munpack(d['chart'])
  minor=C[0][0]*C[2][3]-C[0][1]*C[2][2]
  assert minor==zunpack(r['nonzero_reshuffle_minor'])and minor
  return
 if r['status']=='counterexample':
  v,w=[vu(v)for v in d['state_vectors']];O=munpack(d['observable'])
  def reduction(v):
   n=sum(x.norm()for x in v);return [[sum(v[2*i+b]*v[2*j+b].c()for b in range(2))/n for j in range(2)]for i in range(2)]
  A,B=reduction(v),reduction(w);assert A==B==munpack(r['same_A_marginal'])
  a,b=[ip(q,mv(O,q))/sum(x.norm()for x in q)for q in(v,w)]
  assert a!=b and [a,b]==[zunpack(x)for x in r['expectations']]and a-b==zunpack(r['difference']);return
 C,D0=munpack(d['CA']),munpack(d['CB']);vs=[vu(v)for v in d['physical_vectors']];A=munpack(d['local_observable'])
 norm=sum(x.norm()for v in vs for x in v)
 # Direct subsystem reduction by vector slices rather than matrix partial trace.
 reduced=[[sum(v[2*i+b]*v[2*j+b].c()for v in vs for b in range(2))/norm for j in range(2)]for i in range(2)]
 assert reduced==munpack(r['physical_marginal'])
 KA=munpack(r['chart_marginal']);assert mm(mm(C,KA),adj(C))==reduced
 X=kron(minv2(C),minv2(D0));W=[mv(X,v)for v in vs];G=mm(adj(D0),D0)
 # Explicit weighted Gram contraction of covariant coordinates.
 direct=[[sum(G[c][b]*v[2*i+b]*v[2*j+c].c()for v in W for b in range(2)for c in range(2))/norm for j in range(2)]for i in range(2)]
 assert KA==direct
 expect=sum(reduced[i][j]*A[j][i]for i in range(2)for j in range(2))
 assert expect==zunpack(r['expectation'])==zunpack(r['direct_amplitude_expectation'])

def check_markov(r):
 d=r['input'];P=[ff(q)for q in d['P']];lab=d['labels'];n=len(P)
 if r['status']=='refused':
  a,b,x=r['negative_entry'];assert P[a][b]==F(x)<0;return
 assert all(sum(p)==1 and min(p)>=0 for p in P)
 R=[[sum(p[k]for k in range(n)if lab[k]==j)for j in range(3)]for p in P]
 if r['status']=='counterexample':
  a,b=r['point_mass_states'];assert lab[a]==lab[b]and R[a]!=R[b]and [R[a],R[b]]==[ff(q)for q in r['next_aggregate']];return
 Q=[ff(q)for q in r['quotient']]
 assert all(R[i]==Q[lab[i]]for i in range(n))
 # Independent repeated one-step arithmetic, no full path expansion.
 u=ff(d['initial']);a=[sum(u[k]for k in range(n)if lab[k]==i)for i in range(3)]
 for _ in range(2):
  u=[sum(u[i]*P[i][j]for i in range(n))for j in range(n)]
  a=[sum(a[i]*Q[i][j]for i in range(3))for j in range(3)]
 assert a==ff(r['two_step_aggregate'])==[sum(u[k]for k in range(n)if lab[k]==i)for i in range(3)]

def check_differential(r):
 d=r['input'];m,q,y=(punpack(d[k])for k in ('m','q','trajectory'))
 if r['status']=='refused':
  t=F(r['singular_time']);assert 0<t<1 and pe(m,t,0)==pe(q,t,0)==0 and not r['original_division_defined'];return
 # Differentiate fully expanded residual, independent of generator's
 # product-rule expression. Anchor plus derivative equality sufficient.
 delta=pa(pm(m,y),ps(q,-1));assert pd(delta,0)=={} and punpack(r['derivative_residual'])=={}
 a=F(d['anchor']);b=pe(delta,a,0);assert b==F(r['anchor_residual'])
 if r['status']=='pass':assert b==0 and delta=={}
 else:assert b!=0 and pe(delta,F(r['witness']),0)==b
 for t,v in r['pointwise_residuals']:
  t=F(t);assert pe(m,t,0)*pe(y,t,0)-pe(q,t,0)==F(v)

def check_flux(r):
 d=r['input'];edges=d['edges'];s=ff(d['source']);obs=d['observed_edges'];g=ff(d['observed_flux']);n=len(s)
 if r['status']=='refused':assert sum(s)==F(r['incompatible_source_sum'])!=0;return
 def ledger(v):
  o=[F(0)]*n
  for (a,b),x in zip(edges,v):o[a]+=x;o[b]-=x
  return o
 f=ff(d['actual_flux']);alt=ff(r['alternative_flux']);w=ff(d['observable'])
 assert f!=alt and ledger(f)==ledger(alt)==s and [f[k]for k in obs]==[alt[k]for k in obs]==g
 a=sum(x*y for x,y in zip(w,f));b=sum(x*y for x,y in zip(w,alt))
 if r['status']=='pass':
  c=ff(r['source_dual']);e=ff(r['observation_dual'])
  assert w==[c[x]-c[y]+sum(e[j]for j,o in enumerate(obs)if k==o)for k,(x,y)in enumerate(edges)]
  assert a==b==F(r['observable_value'])==sum(x*y for x,y in zip(c,s))+sum(x*y for x,y in zip(e,g))
 else:
  assert a!=b and [a,b]==ff(r['different_observables'])
  k=ff(r['null_flow']);assert any(k)and ledger(k)==[F(0)]*n and all(k[j]==0 for j in obs)

FUN={'piola-boundary':check_piola,'metric-density-channel':check_density,'bipartite-observable':check_bipartite,'markov-lumpability':check_markov,'differential-domain':check_differential,'pde-flux-identifiability':check_flux}
def main():
 data=json.loads((D/'cases.json').read_text());assert [r['id']for r in data]==list(range(8200,10000));seen=set();start=time.time();counts=collections.Counter();proof=[]
 for r in data:
  sha=hashlib.sha256(json.dumps(r['input'],sort_keys=True,separators=(',',':')).encode()).hexdigest();assert sha==r['input_sha256'] and sha not in seen;seen.add(sha)
  try:FUN[r['family']](r)
  except Exception as e:print('FAILED',r['id'],repr(e),flush=True);raise
  counts[r['status']]+=1;proof.append(dict(id=r['id'],status=r['status'],input_sha256=sha,exact_replay=True))
  if (r['id']-8199)%300==0:print('checked',r['id'],round(time.time()-start,2),flush=True)
 # Deliberately corrupt one admitted certificate per family, not the input.
 modifications={'piola-boundary':'volume_integral','metric-density-channel':'metric_trace','bipartite-observable':'expectation','markov-lumpability':'two_step_aggregate','differential-domain':'anchor_residual','pde-flux-identifiability':'observable_value'}
 tampered=[]
 for fam,key in modifications.items():
  r=copy.deepcopy(next(r for r in data if r['family']==fam and r['status']=='pass'))
  v=r[key]
  if isinstance(v,list):v[0]=fmt(F(v[0])+1)
  else:r[key]=fmt(F(v)+1)
  try:FUN[fam](r)
  except (AssertionError,ValueError):tampered.append(dict(id=r['id'],family=fam,corrupt_field=key,refused=True))
  else:raise AssertionError('tamper accepted '+fam)
 result=dict(verified=len(proof),unique_inputs=len(seen),status=counts,tamper_rejected=tampered,all_exact=True,rows=proof)
 (D/'independent-receipt.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
 print('verified',len(proof),counts,'tamper refusals',len(tampered),flush=True)
if __name__=='__main__':main()
