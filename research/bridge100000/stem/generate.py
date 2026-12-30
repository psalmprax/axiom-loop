"""18,000 exact compositional uncertainty-aware STEM cases, IDs82000..99999.
No ID nonce: q(j) always sets an actual physical/mathematical parameter."""
import json,hashlib,collections,random,time
from pathlib import Path
from exact import *
D=Path(__file__).parent
def case(i,f,status,inp,**proof):return dict(id=i,family=f,input=inp,status=status,**proof)
def q(j):return F(j+2,j+3)
def rr(r):return F(r.randint(-6,6),r.randint(1,5))
def pos(r):return F(r.randint(1,8),r.randint(1,5))
def zz(r):return z(rr(r),rr(r))
def ints(v):return [vv(a)for a in v]
def interval_intersection(A):
 return max(a for a,b in A),min(b for a,b in A)
def latent_range(bounds,a,b,u,v):
 e,X,Y=bounds
 return interval_intersection([e,((u-X[1])/a,(u-X[0])/a),((v-Y[1])/b,(v-Y[0])/b)])
def nuisance(i,j,r):
 a=1+q(j);b=pos(r);u=rr(r);v=rr(r)
 if j>=2500:
  R=pos(r);e=(-R,R)
  # Each observed coordinate independently permits e, but intervals for
  # shared nuisance are disjoint: left e negative, right e positive.
  E1=(-R,-R/2);E2=(R/2,R)
  X=(u-a*E1[1],u-a*E1[0]);Y=(v-b*E2[1],v-b*E2[0])
  lo,hi=latent_range((e,X,Y),a,b,u,v);assert lo>hi
  return case(i,'shared-affine-uncertainty','refused',dict(a=fmt(a),b=fmt(b),observed=vv([u,v]),bounds=ints([e,X,Y]),claim='one shared nuisance fits both exact readings'),incompatible_intersection=vv([lo,hi]),marginal_nuisance_intervals=ints([E1,E2]))
 R=pos(r);e0=R*rr(r)/8
 if abs(e0)>=R/2:e0=R/3
 x0=u-a*e0;y0=v-b*e0
 ex=pos(r);ey=pos(r)
 bounds=((-R,R),(x0-ex,x0+ex),(y0-ey,y0+ey))
 lo,hi=latent_range(bounds,a,b,u,v);assert lo<e0<hi
 # Exact conditional line through three-dimensional box.
 points=[(u-a*t,v-b*t,t)for t in(lo,hi)]
 for x,y,t in points:
  assert x+a*t==u and y+b*t==v
  assert bounds[0][0]<=t<=bounds[0][1]and bounds[1][0]<=x<=bounds[1][1]and bounds[2][0]<=y<=bounds[2][1]
 target=b*u-a*v
 assert all(b*x-a*y==target for x,y,t in points)
 inp=dict(a=fmt(a),b=fmt(b),observed=vv([u,v]),bounds=ints(bounds),claim='sharp conditional interval and cancelling nuisance'if j<1500 else'point identification of hidden x and independent nuisance boxes')
 if j<1500:
  return case(i,'shared-affine-uncertainty','pass',inp,feasible_nuisance=vv([lo,hi]),x_interval=vv([points[1][0],points[0][0]]),cancelled_observable=fmt(target),endpoint_witnesses=ints(points))
 # Wrong separate marginal conditioning admits incompatible nuisance pair
 # and destroys exact cancellation; also actual x nonidentified.
 xlo=points[1][0];yhi=points[0][1];wrong=b*xlo-a*yhi
 assert wrong<target and points[0][0]!=points[1][0]
 return case(i,'shared-affine-uncertainty','counterexample',inp,actual_same_reading_witnesses=ints(points),different_x_values=vv([points[0][0],points[1][0]]),correct_invariant=fmt(target),spurious_independent_pair=vv([xlo,yhi]),wrong_observable=fmt(wrong))

def chart(j,r):
 return [[z(2+q(j)),z(F(r.randint(1,3),13),F(r.randint(1,4),17))],[z(),z(2+pos(r))]]
def instrument(i,j,r):
 p=q(j);a=(1-p*p)/(1+p*p);b=2*p/(1+p*p)
 P0=[[z(1),z()],[z(),z(a)]];P1=[[z(),z(b)],[z(),z()]]
 Es=[zm([[1,0],[0,0]]),zm([[0,0],[0,1]])];Us=[ident(2),zm([[0,1],[1,0]])]
 C1=chart(j,r);C2=chart(j+3001,r);X1=minv2(C1);X2=minv2(C2)
 v=[z(1),zz(r)+z(p,1)]
 if j>=2500:v=[z(1),z()]
 n=sum(x.norm()for x in v)
 # Physical noise branch vectors, then projective outcome.
 pv=[mv(P,v)for P in(P0,P1)]
 w=[[mv(E,x)for x in pv]for E in Es]
 ps=[sum(x.norm()for v0 in row for x in v0)/n for row in w];assert sum(ps)==1
 inp=dict(state=vp(v),damping_kraus=[mpack(P0),mpack(P1)],measure=[mpack(E)for E in Es],correction=[mpack(U)for U in Us],C1=mpack(C1),C2=mpack(C2),claim='retain record and compose metric-aware instrument'if j<1500 else 'forget and independently resample correction'if j<2500 else 'postselect zero-probability outcome')
 if j>=2500:
  assert ps[1]==0
  return case(i,'noisy-instrument-composition','refused',inp,outcome=1,probability='0',normalization_defined=False)
 assert ps[0]>0 and ps[1]>0
 if j<1500:
  # Source amplitude C1 coordinates -> noise C2 -> projection C2 -> correction C1.
  A=[mm(mm(X2,P),C1)for P in (P0,P1)];M=[mm(mm(X2,E),C2)for E in Es];U=[mm(mm(X1,V),C2)for V in Us]
  composed=[[mm(mm(U[o],M[o]),A[k])for k in range(2)]for o in range(2)]
  G1=mm(adj(C1),C1);G2=mm(adj(C2),C2)
  assert ma(mm(mm(adj(A[0]),G2),A[0]),mm(mm(adj(A[1]),G2),A[1]))==G1
  assert ma(mm(mm(adj(M[0]),G2),M[0]),mm(mm(adj(M[1]),G2),M[1]))==G2
  for x in U:assert mm(mm(adj(x),G1),x)==G2
  t=mv(X1,v);qs=[]
  for o in range(2):
   out=[mv(K,t)for K in composed[o]]
   m=sum(ip(z0,mv(G1,z0)).r for z0 in out)/n
   assert m==ps[o];qs.append(m)
   for k,x in enumerate(out):assert mv(C1,x)==mv(Us[o],w[o][k])
  # Physical recorded adaptive map resets excited probability to zero.
  exc=sum(mv(Us[o],z0)[1].norm()for o in range(2)for z0 in w[o])/n;assert exc==0
  return case(i,'noisy-instrument-composition','pass',inp,coordinate_composed_kraus=[[mpack(K)for K in row]for row in composed],outcome_probabilities=vv(qs),weighted_trace_preserved=True,adaptive_excited_probability='0')
 wrong=sum(ps[o]*mv(Us[o],z0)[1].norm()/n for o in range(2)for row in w for z0 in row)
 right=sum(mv(Us[o],z0)[1].norm()/n for o in range(2)for z0 in w[o])
 assert wrong==2*ps[0]*ps[1]>0 and right==0
 return case(i,'noisy-instrument-composition','counterexample',inp,outcome_probabilities=vv(ps),correct_excited_probability=fmt(right),wrong_excited_probability=fmt(wrong))

def moving(i,j,r):
 U,T=px(),py();p=q(j)
 a=pa(pconst(1+p),ps(T,pos(r)));b=pa(pconst(pos(r)),ps(T,pos(r)))
 c=pa(pconst(1+pos(r)),ps(T,p));d=pa(pconst(pos(r)),ps(T,pos(r)))
 if j>=2500:
  c=pa(T,pconst(-p));S=pa(pm(c,U),d);X=pa(pm(a,S),b)
  assert pe(pd(X,0),F(1,2),p)==0
  return case(i,'composed-moving-boundary','refused',dict(stage_scale=ppack(a),stage_shift=ppack(b),inner_scale=ppack(c),inner_shift=ppack(d),domain='u,t in [0,1]',claim='regular moving coordinate chart'),singular_time=fmt(p),zero_jacobian=True)
 S=pa(pm(c,U),d);X=pa(pm(a,S),b);J=pd(X,0);Xt=pd(X,1)
 phi=pa(ps(pp(U,2),F(1,2)),ps(pm(U,T),pos(r)),ps(pm(U,pp(T,2)),p),ps(U,pos(r)))
 rho=pd(phi,0);f=ps(pd(phi,1),-1)
 R0=pc(rho,X,T);F0=pc(f,X,T)
 Rh=pm(J,R0);Fh=pa(F0,ps(pm(R0,Xt),-1))
 assert pa(pd(Rh,1),pd(Fh,0))=={}
 # Stage-by-stage pullback including intermediate motion.
 Z=pa(pm(a,U),b);R1=pm(a,pc(rho,Z,T));F1=pa(pc(f,Z,T),ps(pm(pc(rho,Z,T),pd(Z,1)),-1))
 R2=pm(c,pc(R1,S,T));F2=pa(pc(F1,S,T),ps(pm(pc(R1,S,T),pd(S,1)),-1))
 assert R2==Rh and F2==Fh
 # Boundary mass directly from physical primitive at the moving endpoints.
 M0=pe(phi,pe(X,1,0),0)-pe(phi,pe(X,0,0),0)
 M1=pe(phi,pe(X,1,1),1)-pe(phi,pe(X,0,1),1)
 B0=edge(Fh,0,0);B1=edge(Fh,0,1)
 assert M1-M0+B1-B0==0
 inp=dict(stage_scale=ppack(a),stage_shift=ppack(b),inner_scale=ppack(c),inner_shift=ppack(d),physical_potential=ppack(phi),domain='u,t in [0,1]',claim='compose both mesh velocities'if j<1500 else'omit inner mesh motion')
 if j<1500:
  return case(i,'composed-moving-boundary','pass',inp,composed_density=ppack(Rh),relative_flux=ppack(Fh),mass_endpoints=vv([M0,M1]),integrated_boundary_flux=vv([B0,B1]),continuity_residual=[])
 wrong=pc(F1,S,T);res=pa(pd(Rh,1),pd(wrong,0))
 w=pe(res,F(1,2),F(1,3));assert w!=0
 return case(i,'composed-moving-boundary','counterexample',inp,witness=vv([F(1,2),F(1,3)]),correct_continuity_residual='0',wrong_residual=fmt(w),missing_flux=ppack(pa(Fh,ps(wrong,-1))))

def rowmul(p,A):return [sum(p[i]*A[i][j]for i in range(len(p)))for j in range(len(A[0]))]
def markov_reward(i,j,r):
 a=1+q(j);b=pos(r);labs=[0,0,1,1];Qbar=[[-a,a],[b,-b]];Q=[]
 for k in range(4):
  rate=a if k<2 else b;s=F(r.randint(1,8),10);v=[F(0)]*4
  dst=[2,3]if k<2 else[0,1];v[dst[0]]=rate*s;v[dst[1]]=rate*(1-s);v[k^1]=pos(r);v[k]=-sum(v)
  Q.append(v)
 if j>=2500:
  Q[0][2]=-q(j);Q[0][0]=-sum(Q[0][k]for k in range(1,4))
  return case(i,'markov-reward-closure','refused',dict(Q=ints(Q),labels=labs,claim='valid continuous-time Markov generator'),negative_offdiagonal=[0,2,fmt(Q[0][2])])
 rg=[rr(r),rr(r)];reward=[rg[k]for k in labs]
 if j>=1500:
  reward[1]+=q(j);assert reward[0]!=reward[1]
  return case(i,'markov-reward-closure','counterexample',dict(Q=ints(Q),labels=labs,reward=vv(reward),claim='lumpable observed dynamics identify hidden accumulated reward'),same_aggregate=['1','0'],point_mass_states=[0,1],reward_initial_derivatives=vv([reward[0],reward[1]]),lumpable=True)
 u=[pos(r)for _ in range(4)];u=[x/sum(u)for x in u];agg=[u[0]+u[1],u[2]+u[3]]
 p=u;v=agg;jet=[]
 for k in range(5):
  dp=[p[0]+p[1],p[2]+p[3]];g=sum(x*y for x,y in zip(p,reward));h=sum(x*y for x,y in zip(v,rg));assert dp==v and g==h
  jet.append(dict(order=k,aggregate_derivative=vv(v),reward_derivative_order=k+1,reward_derivative=fmt(g)))
  p=rowmul(p,Q);v=rowmul(v,Qbar)
 return case(i,'markov-reward-closure','pass',dict(Q=ints(Q),labels=labs,reward=vv(reward),initial=vv(u),claim='strong lumpability plus observable reward'),quotient=ints(Qbar),class_reward=vv(rg),derivative_jets=jet)

# Lagrange interpolation preserving shared measurement uncertainty.
def lagbasis(ts,k):
 P=pconst(1);den=F(1)
 for j,t in enumerate(ts):
  if j!=k:P=pm(P,pa(px(),pconst(-t)));den*=ts[k]-t
 assert den
 return ps(P,1/den)
def interp(i,j,r):
 p=q(j);ts=[F(0),p,1+p]
 centers=[rr(r),rr(r),rr(r)];rs=[pos(r),pos(r),pos(r)];bounds=[(c-a,c+a)for c,a in zip(centers,rs)];target=2+p
 if j>=2500:
  ts[2]=ts[1];b=bounds[1];bounds[2]=(b[1]+p,b[1]+2*p)
  return case(i,'interval-interpolation','refused',dict(nodes=vv(ts),observations=ints(bounds),degree_bound=2,claim='one polynomial fits inconsistent repeated observation'),duplicate_node=fmt(ts[1]),disjoint_measurement_intervals=ints([bounds[1],bounds[2]]))
 L=[lagbasis(ts,k)for k in range(3)]
 W=[pe(a,target,0)for a in L];DW=[pe(pd(a,0),target,0)for a in L]
 if j<1500:
  def bounds_for(w):
   c=sum(a*b for a,b in zip(w,centers));r=sum(abs(a)*b for a,b in zip(w,rs));return c-r,c+r
  V=bounds_for(W);G=bounds_for(DW)
  # Independent exact eight-corner enumeration.
  corners=[(bounds[0][a],bounds[1][b],bounds[2][c])for a in (0,1)for b in (0,1)for c in (0,1)]
  values=[sum(a*b for a,b in zip(W,c))for c in corners];der=[sum(a*b for a,b in zip(DW,c))for c in corners]
  assert V==(min(values),max(values))and G==(min(der),max(der))
  return case(i,'interval-interpolation','pass',dict(nodes=vv(ts),observations=ints(bounds),degree_bound=2,target=fmt(target),claim='sharp scalar value and derivative intervals within degree-2 family'),value_interval=vv(V),derivative_interval=vv(G),value_weights=vv(W),derivative_weights=vv(DW),corner_values=vv(values),corner_derivatives=vv(der))
 # Finite samples cannot certify degree bound. Polynomial alias vanishes at
 # all measured nodes, but changes target and derivative.
 base=pa(*(ps(a,c)for a,c in zip(L,centers)));alias=pconst(1)
 for t in ts:alias=pm(alias,pa(px(),pconst(-t)))
 alt=pa(base,ps(alias,p+2));assert all(pe(base,t,0)==pe(alt,t,0)==c for t,c in zip(ts,centers))
 assert pe(base,target,0)!=pe(alt,target,0)
 return case(i,'interval-interpolation','counterexample',dict(nodes=vv(ts),observations=ints(bounds),target=fmt(target),claim='finite measurement intervals alone identify unrestricted polynomial law'),base_polynomial=ppack(base),alternative_polynomial=ppack(alt),target_values=vv([pe(base,target,0),pe(alt,target,0)]),target_derivatives=vv([pe(pd(base,0),target,0),pe(pd(alt,0),target,0)]))

def interface(i,j,r):
 p=q(j);n=3+j%3
 d=[rr(r)for _ in range(n)];d[0]=p
 sums=[F(0)]
 for v in d:sums.append(sums[-1]+v)
 if j>=2500:
  # Local impossible interface pair already fails after translating
  # into common f0 coordinate.
  Js=[(F(0),F(1))for _ in range(n+1)];Js[1]=(F(2)+p,F(3)+p)
  B=[(l-s,h-s)for(l,h),s in zip(Js,sums)]
  return case(i,'conservative-interface-uncertainty','refused',dict(cell_storage_deltas=vv(d),edge_intervals=ints(B),claim='local conservative interface has feasible shared flux'),incompatible_cell=0,shifted_intervals=ints(Js))
 if j>=1500:
  # Adjacent translated intervals overlap, global chain infeasible.
  Js=[(p+F(k,2),p+F(k,2)+1)for k in range(n+1)]
  B=[(l-s,h-s)for(l,h),s in zip(Js,sums)]
  locals=[interval_intersection([Js[k],Js[k+1]])for k in range(n)]
  assert all(a<=b for a,b in locals)
  lo,hi=interval_intersection(Js);assert lo>hi
  return case(i,'conservative-interface-uncertainty','counterexample',dict(cell_storage_deltas=vv(d),edge_intervals=ints(B),claim='pairwise local consistency implies global shared-flux consistency'),local_feasible_translated_intervals=ints(locals),empty_global_intersection=vv([lo,hi]),shifted_intervals=ints(Js))
 # Construct all translated intervals containing same real center.
 f0=rr(r);Js=[(f0-pos(r),f0+pos(r))for _ in range(n+1)]
 B=[(l-s,h-s)for(l,h),s in zip(Js,sums)];lo,hi=interval_intersection(Js);assert lo<hi
 Fw=[[z-s for s in sums]for z in (lo,hi)]
 for f in Fw:
  assert all(B[k][0]<=v<=B[k][1]for k,v in enumerate(f))
  assert all(f[k]-f[k+1]==d[k]for k in range(n))
  assert f[0]-f[-1]==sum(d)
 return case(i,'conservative-interface-uncertainty','pass',dict(cell_storage_deltas=vv(d),edge_intervals=ints(B),claim='joint shared flux feasible and conservation global'),global_left_flux_interval=vv([lo,hi]),endpoint_flux_vectors=ints(Fw),net_storage_delta=fmt(sum(d)))
FUN=[nuisance,instrument,moving,markov_reward,interp,interface]
def main():
 D.mkdir(exist_ok=True);start=time.time();counts=collections.Counter();families={};seen=set();tmp=D/'cases.tmp'
 # Stream JSON array incrementally; compact receipts keep memory bounded.
 with tmp.open('w')as f:
  f.write('[');first=True
  for family,fun in enumerate(FUN):
   cc=collections.Counter()
   for j in range(3000):
    i=82000+3000*family+j;r=random.Random(i*820019+301231)
    try:x=fun(i,j,r)
    except Exception as e:print('FAILED',i,repr(e),flush=True);raise
    sha=hashlib.sha256(json.dumps(x['input'],sort_keys=True,separators=(',',':')).encode()).hexdigest();assert sha not in seen;seen.add(sha);x['input_sha256']=sha
    if not first:f.write(',');first=False
    else:first=False
    f.write(json.dumps(x,separators=(',',':')));cc[x['status']]+=1;counts[x['status']]+=1
   families[fun.__name__]=dict(cc);print(family,len(seen),round(time.time()-start,2),cc,flush=True)
   f.flush()
  f.write(']\n')
 assert len(seen)==18000;tmp.replace(D/'cases.json')
 (D/'summary.json').write_text(json.dumps(dict(total=len(seen),unique_inputs=len(seen),status=counts,by_family=families,seconds=time.time()-start,exact=True),indent=2)+'\n')
if __name__=='__main__':main()
