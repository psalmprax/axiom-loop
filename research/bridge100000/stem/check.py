"""Receipt-only independent checker for compositional cross-STEM cases.
Uses exact arithmetic substrate, never imports generation/search."""
import json,hashlib,copy,collections,time
from pathlib import Path
from exact import *
D=Path(__file__).parent
def check_nuisance(r):
 d=r['input'];a,b=F(d['a']),F(d['b']);u,v=ff(d['observed']);E,X,Y=[ff(x)for x in d['bounds']]
 low=max(E[0],(u-X[1])/a,(v-Y[1])/b);high=min(E[1],(u-X[0])/a,(v-Y[0])/b)
 if r['status']=='refused':
  assert low>high and [low,high]==ff(r['incompatible_intersection'])
  intervals=[ff(x)for x in r['marginal_nuisance_intervals']]
  assert intervals==[[(u-X[1])/a,(u-X[0])/a],[(v-Y[1])/b,(v-Y[0])/b]]
  for l,h in intervals:assert E[0]<=l<=h<=E[1]
  assert intervals[0][1]<intervals[1][0];return
 def witness(p):
  x,y,t=p;assert E[0]<=t<=E[1]and X[0]<=x<=X[1]and Y[0]<=y<=Y[1]and x+a*t==u and y+b*t==v
 if r['status']=='pass':
  assert ff(r['feasible_nuisance'])==[low,high]and low<high
  points=[ff(x)for x in r['endpoint_witnesses']]
  for p in points:witness(p)
  assert [points[0][2],points[1][2]]==[low,high]
  assert ff(r['x_interval'])==[points[1][0],points[0][0]]
  assert all(b*x-a*y==F(r['cancelled_observable'])==b*u-a*v for x,y,t in points)
 else:
  z=[ff(x)for x in r['actual_same_reading_witnesses']]
  for p in z:witness(p)
  assert [v[0]for v in z]==ff(r['different_x_values'])and z[0][0]!=z[1][0]
  x,y=ff(r['spurious_independent_pair']);assert (u-x)/a!=(v-y)/b and F(r['wrong_observable'])==b*x-a*y!=F(r['correct_invariant'])==b*u-a*v

def check_instrument(r):
 d=r['input'];v=vu(d['state']);Ps=[munpack(p)for p in d['damping_kraus']];Es=[munpack(p)for p in d['measure']];Us=[munpack(p)for p in d['correction']];C1,C2=munpack(d['C1']),munpack(d['C2']);n=ip(v,v).r
 assert ma(mm(adj(Ps[0]),Ps[0]),mm(adj(Ps[1]),Ps[1]))==ident(2)
 assert ma(mm(adj(Es[0]),Es[0]),mm(adj(Es[1]),Es[1]))==ident(2)
 # Independent physical density after noise, then projective outcome
 # probabilities computed as trace, rather than generator's pure branches.
 rho=ms(outer(v),1/n);noise=ma(mm(mm(Ps[0],rho),adj(Ps[0])),mm(mm(Ps[1],rho),adj(Ps[1])))
 post=[mm(mm(E,noise),adj(E))for E in Es];probs=[tr(x).r for x in post]
 assert sum(probs)==1
 if r['status']=='refused':
  assert probs[r['outcome']]==F(r['probability'])==0 and not r['normalization_defined'];return
 assert probs==ff(r['outcome_probabilities'])
 Y=[mm(mm(U,B),adj(U))for U,B in zip(Us,post)];right=Y[0][1][1].r+Y[1][1][1].r
 if r['status']=='counterexample':
  avg=ma(*post);M=[mm(mm(U,avg),adj(U))for U in Us]
  wrong=sum(p*A[1][1].r for p,A in zip(probs,M))
  assert right==F(r['correct_excited_probability'])==0 and wrong==F(r['wrong_excited_probability'])>0;return
 K=[[munpack(A)for A in row]for row in r['coordinate_composed_kraus']]
 G1=mm(adj(C1),C1);G2=mm(adj(C2),C2);X1=minv2(C1);X2=minv2(C2)
 # Check each ordered composition directly in physical coordinates.
 tp=[[z(),z()],[z(),z()]]
 for o in range(2):
  for k in range(2):
   A=K[o][k];assert mm(mm(C1,A),X1)==mm(mm(Us[o],Es[o]),Ps[k])
   tp=ma(tp,mm(mm(adj(A),G1),A))
 assert tp==G1 and r['weighted_trace_preserved']
 # Also verify intermediate chart transition itself preserves physical trace.
 A=[mm(mm(X2,P),C1)for P in Ps]
 assert ma(mm(mm(adj(A[0]),G2),A[0]),mm(mm(adj(A[1]),G2),A[1]))==G1
 assert right==F(r['adaptive_excited_probability'])

def check_moving(r):
 d=r['input'];a,b,c,h=(punpack(d[k])for k in ('stage_scale','stage_shift','inner_scale','inner_shift'));U,T=px(),py()
 S=pa(pm(c,U),h);X=pa(pm(a,S),b);J=pd(X,0)
 if r['status']=='refused':
  t=F(r['singular_time']);assert 0<t<1 and pe(J,F(1,2),t)==0 and r['zero_jacobian'];return
 phi=punpack(d['physical_potential'])
 # Independent exact pullback via primitive: rho_hat = partial_u phi(X,t),
 # flux_hat = -partial_t phi(X,t). Mixed derivatives commute identically.
 H=pc(phi,X,T);Rh=pd(H,0);Fh=ps(pd(H,1),-1)
 assert pa(pd(Rh,1),pd(Fh,0))=={}
 if r['status']=='pass':
  assert Rh==punpack(r['composed_density'])and Fh==punpack(r['relative_flux'])
  M0=pe(H,1,0)-pe(H,0,0);M1=pe(H,1,1)-pe(H,0,1)
  B0=edge(Fh,0,0);B1=edge(Fh,0,1)
  assert M1-M0+B1-B0==0 and [M0,M1]==ff(r['mass_endpoints'])and [B0,B1]==ff(r['integrated_boundary_flux'])
 else:
  # Incorrect omit intermediate motion is correct flux + rho A dS/dt.
  Rphys=pc(pd(phi,0),X,T);missing=ps(pm(pm(Rphys,a),pd(S,1)),-1)
  assert missing==punpack(r['missing_flux'])
  wrong=pa(Fh,ps(missing,-1));res=pa(pd(Rh,1),pd(wrong,0))
  u,t=ff(r['witness']);assert pe(res,u,t)==F(r['wrong_residual'])!=0 and r['correct_continuity_residual']=='0'

def check_reward(r):
 d=r['input'];Q=[ff(x)for x in d['Q']];labs=d['labels'];n=len(Q)
 if r['status']=='refused':
  a,b,x=r['negative_offdiagonal'];assert a!=b and Q[a][b]==F(x)<0;return
 assert all(sum(row)==0 and all(x>=0 for j,x in enumerate(row)if i!=j)for i,row in enumerate(Q))
 R=[[sum(row[k]for k in range(n)if labs[k]==b)for b in range(2)]for row in Q]
 assert R[0]==R[1]and R[2]==R[3]
 reward=ff(d['reward'])
 if r['status']=='counterexample':
  a,b=r['point_mass_states'];assert labs[a]==labs[b]and reward[a]!=reward[b]and [reward[a],reward[b]]==ff(r['reward_initial_derivatives']);return
 Qbar=[ff(x)for x in r['quotient']];g=ff(r['class_reward']);assert Qbar==[R[0],R[2]]and all(reward[i]==g[labs[i]]for i in range(n))
 # Differentiate column observables via Q action, contract the original
 # initial distribution each time, not generator's repeated row evolution.
 h=[[F(int(labs[i]==b))for i in range(n)]for b in range(2)]
 u=ff(d['initial']);v=reward[:]
 def action(x):return [sum(a*b for a,b in zip(row,x))for row in Q]
 for k,jet in enumerate(r['derivative_jets']):
  assert jet['order']==k and jet['reward_derivative_order']==k+1
  assert [sum(a*b for a,b in zip(u,x))for x in h]==ff(jet['aggregate_derivative'])
  assert sum(a*b for a,b in zip(u,v))==F(jet['reward_derivative'])
  h=[action(x)for x in h];v=action(v)

def newton(ts,ys,t):
 a=(ys[1]-ys[0])/(ts[1]-ts[0]);b=(ys[2]-ys[1])/(ts[2]-ts[1]);c=(b-a)/(ts[2]-ts[0])
 return ys[0]+a*(t-ts[0])+c*(t-ts[0])*(t-ts[1]),a+c*(2*t-ts[0]-ts[1])
def check_interp(r):
 d=r['input'];ts=ff(d['nodes']);B=[ff(x)for x in d['observations']]
 if r['status']=='refused':
  assert ts[1]==ts[2]==F(r['duplicate_node'])and B[1][1]<B[2][0];return
 t=F(d['target'])
 if r['status']=='counterexample':
  a,b=punpack(r['base_polynomial']),punpack(r['alternative_polynomial'])
  for x,(l,h)in zip(ts,B):
   assert l<=pe(a,x,0)==pe(b,x,0)<=h
  x,y=pe(a,t,0),pe(b,t,0);assert x!=y and [x,y]==ff(r['target_values'])
  assert [pe(pd(a,0),t,0),pe(pd(b,0),t,0)]==ff(r['target_derivatives']);return
 # Newton divided differences at each of eight observed interval corners,
 # independent of Lagrange basis source formula.
 C=[newton(ts,[B[0][a],B[1][b],B[2][c]],t)for a in(0,1)for b in(0,1)for c in(0,1)]
 val=[a for a,b in C];der=[b for a,b in C]
 assert val==ff(r['corner_values'])and der==ff(r['corner_derivatives'])
 assert [min(val),max(val)]==ff(r['value_interval'])and [min(der),max(der)]==ff(r['derivative_interval'])
 W=[newton(ts,[F(i==j)for i in range(3)],t)for j in range(3)]
 assert [a for a,b in W]==ff(r['value_weights'])and [b for a,b in W]==ff(r['derivative_weights'])

def check_interface(r):
 d=r['input'];m=ff(d['cell_storage_deltas']);B=[ff(x)for x in d['edge_intervals']];n=len(m)
 # Independent interval recursion forward along interface (not shifting
 # all intervals to f0); every interval tracks feasible current edge.
 run=B[0];bad=None
 for i in range(n):
  run=[max(run[0]-m[i],B[i+1][0]),min(run[1]-m[i],B[i+1][1])]
  if run[0]>run[1]:bad=i;break
 if r['status']=='refused':
  assert bad==r['incompatible_cell'];return
 if r['status']=='counterexample':
  assert bad is not None
  for i in range(n):
   assert max(B[i][0]-m[i],B[i+1][0])<=min(B[i][1]-m[i],B[i+1][1])
  sums=[F(0)]
  for v in m:sums.append(sums[-1]+v)
  J=[(l+s,h+s)for(l,h),s in zip(B,sums)]
  assert [list(x)for x in J]==[ff(x)for x in r['shifted_intervals']]
  l,h=ff(r['empty_global_intersection']);assert [l,h]==[max(a for a,b in J),min(b for a,b in J)] and l>h
  return
 assert bad is None
 # Last-edge feasible interval from recursion shifted by exact storage total.
 a,b=ff(r['global_left_flux_interval']);shift=sum(m);assert [run[0]+shift,run[1]+shift]==[a,b]
 for f in [ff(z)for z in r['endpoint_flux_vectors']]:
  assert all(l<=x<=h for (l,h),x in zip(B,f))and [f[k]-f[k+1]for k in range(n)]==m
  assert f[0]-f[-1]==shift==F(r['net_storage_delta'])

FUN={'shared-affine-uncertainty':check_nuisance,'noisy-instrument-composition':check_instrument,'composed-moving-boundary':check_moving,'markov-reward-closure':check_reward,'interval-interpolation':check_interp,'conservative-interface-uncertainty':check_interface}
def main():
 data=json.loads((D/'cases.json').read_text());assert [x['id']for x in data]==list(range(82000,100000));seen=set();start=time.time();counts=collections.Counter()
 # Compact independent per-record hash/status, no duplicate full inputs.
 rows=[]
 for r in data:
  sha=hashlib.sha256(json.dumps(r['input'],sort_keys=True,separators=(',',':')).encode()).hexdigest();assert sha==r['input_sha256'] and sha not in seen;seen.add(sha)
  try:FUN[r['family']](r)
  except Exception as e:print('FAILED',r['id'],repr(e),flush=True);raise
  counts[r['status']]+=1;rows.append([r['id'],r['status'],sha])
  if (r['id']-81999)%3000==0:print('checked',r['id'],round(time.time()-start,2),flush=True)
 tests={'shared-affine-uncertainty':'cancelled_observable','noisy-instrument-composition':'adaptive_excited_probability','composed-moving-boundary':'mass_endpoints','markov-reward-closure':'class_reward','interval-interpolation':'value_interval','conservative-interface-uncertainty':'net_storage_delta'}
 tamper=[]
 for fam,key in tests.items():
  r=copy.deepcopy(next(r for r in data if r['family']==fam and r['status']=='pass'));v=r[key]
  if isinstance(v,list):v[0]=fmt(F(v[0])+1)
  else:r[key]=fmt(F(v)+1)
  try:FUN[fam](r)
  except (AssertionError,ValueError):tamper.append(dict(id=r['id'],family=fam,field=key,refused=True))
  else:raise AssertionError('tamper accepted '+fam)
 result=dict(verified=len(rows),unique_inputs=len(seen),status=counts,all_exact=True,tamper_rejected=tamper,rows=rows)
 (D/'independent-receipt.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
 print('verified',len(rows),counts,'tamper refusals',len(tamper),flush=True)
if __name__=='__main__':main()
