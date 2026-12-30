import json,hashlib,random,collections,time
from pathlib import Path
from exact import *
D=Path(__file__).parent
def case(i,family,status,inp,**proof):return dict(id=i,family=family,input=inp,status=status,**proof)
def qparam(j):return F(j+2,j+3) # actual varied chart/transition/source parameter, not identifier nonce
def rr(r):return F(r.randint(-6,6),r.randint(1,5))
def zz(r):return z(rr(r),rr(r))
def positive(r):return F(r.randint(1,8),r.randint(1,5))
def poly_c(i,j,a):return {(i,j):F(a)}if a else{}
def piola(i,j,r):
 a=2+qparam(j);b=positive(r);c=positive(r);d=positive(r);e=qparam(j)
 U,V=px(),py()
 if j>=250:
  s=pa(U,pconst(-qparam(j)));X=pa(ps(U,a),pconst(b));Y=pm(s,V)
  return case(i,'piola-boundary','refused',dict(X=ppack(X),Y=ppack(Y),claim='regular chart over closed unit box'),singular_point=vv([qparam(j),F(1,2)]),null_direction=['0','1'])
 s=pa(pconst(b),ps(pp(U,2),c));t=pa(ps(U,d),pconst(e))
 X=pa(ps(U,a),pconst(b));Y=pa(pm(s,V),t)
 P=pa(pconst(1),ps(U,positive(r)),ps(V,positive(r)),ps(pm(U,V),positive(r)))
 Q=pa(pconst(rr(r)),ps(pp(U,2),rr(r)),ps(V,rr(r)),ps(pp(V,2),rr(r)))
 P0,Q0=pc(P,X,Y),pc(Q,X,Y);Yu=pd(Y,0);Yv=pd(Y,1);Xu=pd(X,0)
 # Piola: adj(J) F = [Yv P, -Yu P + Xu Q].
 A=pm(Yv,P0);B=pa(ps(pm(Yu,P0),-1),pm(Xu,Q0));det=pm(Xu,Yv)
 left=pa(pd(A,0),pd(B,1));right=pm(det,pc(pa(pd(P,0),pd(Q,1)),X,Y))
 assert left==right
 flux=[-edge(B,1,0),edge(A,0,1),edge(B,1,1),-edge(A,0,0)]
 # Independent physical oriented line integral F_x dY - F_y dX around CCW.
 pU=pa(pm(P0,pd(Y,0)),ps(pm(Q0,pd(X,0)),-1));pV=pa(pm(P0,pd(Y,1)),ps(pm(Q0,pd(X,1)),-1))
 direct=[edge(pU,1,0),edge(pV,0,1),-edge(pU,1,1),-edge(pV,0,0)]
 assert flux==direct and sum(flux)==integral(right)
 inp=dict(X=ppack(X),Y=ppack(Y),physical_Fx=ppack(P),physical_Fy=ppack(Q),domain='[0,1]^2',claim='Piola with full boundary Jacobian'if j<150 else'omit shear in reference flux')
 if j<150:
  return case(i,'piola-boundary','pass',inp,determinant=ppack(det),reference_Fu=ppack(A),reference_Fv=ppack(B),divergence=ppack(left),boundary_flux=vv(flux),direct_physical_boundary_flux=vv(direct),volume_integral=fmt(integral(right)))
 Bwrong=pm(Xu,Q0);wrong=pa(pd(A,0),pd(Bwrong,1));u,v=F(1,2),F(1,3)
 gap=pe(pa(wrong,ps(right,-1)),u,v);assert gap!=0
 return case(i,'piola-boundary','counterexample',inp,witness=vv([u,v]),correct_divergence=fmt(pe(right,u,v)),wrong_divergence=fmt(pe(wrong,u,v)),gap=fmt(gap),boundary_flux=vv(flux))
def chart2(j,r):
 return [[z(2+qparam(j)),z(F(r.randint(1,3),12),F(r.randint(1,4),13))],[z(0),z(2+positive(r))]]
def density_case(i,j,r):
 C=chart2(j,r);n=2;vs=[[zz(r),zz(r)],[z(1),zz(r)]]
 rho,norm=density(vs)
 if j>=250:
  C[1]=[z(),z()];ker=[-C[0][1],C[0][0]]
  assert mv(C,ker)==[z(),z()]and any(ker)
  return case(i,'metric-density-channel','refused',dict(C=mpack(C),physical_vectors=[vp(v)for v in vs],claim='invertible nonorthogonal density chart'),kernel=vp(ker))
 X=minv2(C);G=mm(adj(C),C);K=mm(mm(X,rho),adj(X))
 # Independent density construction via transformed pure state vectors,
 # retaining the ORIGINAL norm, not Euclidean renormalization.
 W=[mv(X,v)for v in vs];K2=ms(ma(outer(W[0]),outer(W[1])),F(1,norm));assert K==K2 and tr(mm(G,K))==z(1)
 h=qparam(j);alpha=(1-h*h)/(1+h*h);beta=2*h/(1+h*h)
 U=[[z(1),z()],[z(),z(0,1)]];P=[ms(ident(n),alpha),ms(U,beta)];As=[mm(mm(X,p),C)for p in P]
 T=ma(mm(mm(adj(As[0]),G),As[0]),mm(mm(adj(As[1]),G),As[1]));assert T==G
 rho2=ma(mm(mm(P[0],rho),adj(P[0])),mm(mm(P[1],rho),adj(P[1])));K2=ma(mm(mm(As[0],K),adj(As[0])),mm(mm(As[1],K),adj(As[1])))
 assert K2==mm(mm(X,rho2),adj(X))and tr(mm(G,K2))==z(1)
 O=[[z(rr(r)),zz(r)],[z(),z(rr(r))]];O[1][0]=O[0][1].c();OC=mm(mm(adj(C),O),C)
 # Direct observable expectation from physical pure-state channel branches.
 direct=sum((ip(mv(p,w),mv(O,mv(p,w)))for p in P for w in vs),z())/norm
 eq=tr(mm(K2,OC));assert eq==direct==tr(mm(rho2,O))
 inp=dict(C=mpack(C),physical_vectors=[vp(v)for v in vs],kraus=[mpack(p)for p in P],observable=mpack(O),claim='metric-weighted trace and CPTP'if j<150 else'naive Euclidean trace/TP after coordinate change')
 if j<150:
  return case(i,'metric-density-channel','pass',inp,G=mpack(G),density=mpack(K),coordinate_kraus=[mpack(p)for p in As],mapped_output=mpack(K2),expectation=zpack(eq),direct_branch_expectation=zpack(direct),metric_trace=zpack(tr(mm(G,K2))))
 naive=tr(K);naiveTP=ma(mm(adj(As[0]),As[0]),mm(adj(As[1]),As[1]));assert naive!=z(1)and naiveTP!=ident(n)
 return case(i,'metric-density-channel','counterexample',inp,correct_trace=zpack(tr(mm(G,K))),naive_trace=zpack(naive),correct_tp=mpack(T),naive_tp=mpack(naiveTP),expectation=zpack(eq))
def bipartite(i,j,r):
 p=qparam(j);n=4
 if j>=250:
  C=ident(4);C[2]=[z(),z(),z(),z(2+p)];C[3]=[z(),z(),z(2+p),z()]
  # Operator Schmidt reshaping: flattened 2×2 blocks. I and scaled X
  # linearly independent; explicit 2×2 minor.
  b0=[C[0][0],C[0][1],C[1][0],C[1][1]];b1=[C[2][2],C[2][3],C[3][2],C[3][3]]
  minor=b0[0]*b1[1]-b0[1]*b1[0];assert minor
  return case(i,'bipartite-observable','refused',dict(chart=mpack(C),factor_dims=[2,2],claim='product chart assumed without factorization'),nonzero_reshuffle_minor=zpack(minor))
 if j<150:
  C=chart2(j,r);D=chart2(j+301,r);Ci,Di=minv2(C),minv2(D);X=kron(Ci,Di);G=mm(adj(D),D)
  vs=[[zz(r),zz(r),z(1),zz(r)],[z(1),zz(r),zz(r),zz(r)]]
  rho,norm=density(vs);K=mm(mm(X,rho),adj(X));KA=weighted_partial(K,G)
  p0=partial(rho);assert KA==mm(mm(Ci,p0),adj(Ci))
  A=[[z(rr(r)),zz(r)],[z(),z(p)]];A[1][0]=A[0][1].c();O=kron(A,ident(2));AC=mm(mm(adj(C),A),C)
  # Direct from unnormalized vector amplitudes, summing B slices.
  independent=sum((ip(v[b::2],mv(A,v[b::2]))for v in vs for b in range(2)),z())/norm
  q=tr(mm(KA,AC));assert q==independent==tr(mm(rho,O))==tr(mm(p0,A))
  return case(i,'bipartite-observable','pass',dict(CA=mpack(C),CB=mpack(D),physical_vectors=[vp(v)for v in vs],local_observable=mpack(A),claim='weighted partial trace and local observable'),physical_marginal=mpack(p0),chart_marginal=mpack(KA),expectation=zpack(q),direct_amplitude_expectation=zpack(independent))
 # Bell pair with identical A marginal; observable contains nonlocal X⊗X.
 v=[z(1),z(),z(),z(1)];w=[z(1),z(),z(),z(-1)]
 rho,n0=density([v]);sigma,n1=density([w]);assert partial(rho)==partial(sigma)
 X=[[z(),z(1)],[z(1),z()]];L=[[z(rr(r)),z(rr(r))],[z(),z(rr(r))]];L[1][0]=L[0][1]
 O=ma(kron(L,ident(2)),ms(kron(X,X),p));a=tr(mm(rho,O));b=tr(mm(sigma,O))
 assert a!=b and a==ip(v,mv(O,v))/n0 and b==ip(w,mv(O,w))/n1
 return case(i,'bipartite-observable','counterexample',dict(state_vectors=[vp(v),vp(w)],observable=mpack(O),claim='A marginal identifies arbitrary bipartite observable'),same_A_marginal=mpack(partial(rho)),expectations=[zpack(a),zpack(b)],difference=zpack(a-b))
def markov(i,j,r):
 p=qparam(j);n=6;labels=[0,0,1,1,2,2];Q=[]
 for a in range(3):
  v=[positive(r),positive(r),p+positive(r)];tot=sum(v);Q.append([x/tot for x in v])
 P=[]
 for a in range(n):
  row=[]
  for b in range(3):
   s=F(r.randint(1,8),10);q=Q[labels[a]][b];row += [q*s,q*(1-s)]
  P.append(row)
 if j>=250:
  P[0][0]=-p;P[0][1]+=p
  return case(i,'markov-lumpability','refused',dict(P=[vv(v)for v in P],labels=labels,claim='stochastic matrix'),negative_entry=[0,0,fmt(P[0][0])])
 if j>=150:
  eps=P[0][0]/2;P[0][0]-=eps;P[0][2]+=eps
  assert sum(P[0])==1 and min(P[0])>0
  a=[sum(P[0][k]for k in range(n)if labels[k]==b)for b in range(3)];b=[sum(P[1][k]for k in range(n)if labels[k]==c)for c in range(3)]
  assert a!=b
  return case(i,'markov-lumpability','counterexample',dict(P=[vv(v)for v in P],labels=labels,claim='aggregated state determines next aggregate'),same_aggregate=['1','0','0'],point_mass_states=[0,1],next_aggregate=[vv(a),vv(b)])
 for a in range(n):
  assert sum(P[a])==1 and all(sum(P[a][k]for k in range(n)if labels[k]==b)==Q[labels[a]][b]for b in range(3))
 u=[positive(r)for _ in range(n)];u=[x/sum(u)for x in u];agg=[sum(u[k]for k in range(n)if labels[k]==b)for b in range(3)]
 # Full two-step path enumeration.
 target=[sum(u[a]*P[a][b]*P[b][c]for a in range(n)for b in range(n)for c in range(n)if labels[c]==d)for d in range(3)]
 small=[sum(agg[a]*Q[a][b]*Q[b][d]for a in range(3)for b in range(3))for d in range(3)]
 assert target==small
 return case(i,'markov-lumpability','pass',dict(P=[vv(v)for v in P],labels=labels,initial=vv(u),claim='exact Markov coarse dynamics'),quotient=[vv(v)for v in Q],two_step_aggregate=vv(target))
def differential(i,j,r):
 U=px();p=qparam(j)
 y=pa(pconst(rr(r)),ps(U,rr(r)),ps(pp(U,2),rr(r)),ps(pp(U,3),p))
 t0=p
 if j>=250:
  m=pa(U,pconst(-p));q=pm(m,y);assert pe(m,p,0)==pe(q,p,0)==0
  return case(i,'differential-domain','refused',dict(m=ppack(m),q=ppack(q),trajectory=ppack(y),domain=['0','1'],claim='division and chart regular over interval'),singular_time=fmt(p),cleared_residual='0',original_division_defined=False)
 m=pa(pconst(1),ps(pp(U,2),positive(r)));constant=F(0)if j<150 else p
 q=pa(pm(m,y),pconst(-constant));res=pa(pm(m,y),ps(q,-1));Dres=pa(pm(pd(m,0),y),pm(m,pd(y,0)),ps(pd(q,0),-1))
 assert not Dres and res==pconst(constant)
 inp=dict(m=ppack(m),q=ppack(q),trajectory=ppack(y),anchor=fmt(t0),domain=['0','1'],claim='differentiated constraint plus anchor'if j<150 else'derivative alone implies original constraint')
 # Direct trajectory and residual at independent rational points.
 evals=[]
 for h in range(5):
  t=F(h,4);b=pe(m,t,0)*pe(y,t,0)-pe(q,t,0);assert b==constant;evals.append([fmt(t),fmt(b)])
 if j<150:return case(i,'differential-domain','pass',inp,derivative_residual=[],anchor_residual='0',pointwise_residuals=evals)
 return case(i,'differential-domain','counterexample',inp,derivative_residual=[],anchor_residual=fmt(constant),witness=fmt(t0),pointwise_residuals=evals)
def flux(i,j,r):
 p=qparam(j);n=4+j%4;edges=[(a,(a+1)%n)for a in range(n)]+[(0,1),(1,3)]
 f=[rr(r)for _ in edges];f[0]=p
 B=[[int(a==s)-int(a==t)for s,t in edges]for a in range(n)]
 div=lambda x:[sum(q*y for q,y in zip(row,x))for row in B]
 s=div(f);obs=[1,n-1];g=[f[k]for k in obs]
 if j>=250:
  s[0]+=p;assert sum(s)==p!=0
  return case(i,'pde-flux-identifiability','refused',dict(edges=edges,source=vv(s),observed_edges=obs,observed_flux=vv(g),claim='closed conservative flux solution'),incompatible_source_sum=fmt(sum(s)))
 k=[F(0)]*len(edges);k[0]=1;k[n]=-1;assert div(k)==[F(0)]*n and all(k[a]==0 for a in obs)
 alt=[x+p*y for x,y in zip(f,k)]
 assert div(alt)==s and [alt[a]for a in obs]==g and alt!=f
 if j<150:
  c=[rr(r)for _ in range(n)];d=[rr(r)for _ in obs];w=[sum(c[a]*B[a][j]for a in range(n))+sum(d[l]for l,b in enumerate(obs)if j==b)for j in range(len(edges))]
  a=sum(x*y for x,y in zip(w,f));b=sum(x*y for x,y in zip(w,alt));direct=sum(x*y for x,y in zip(c,s))+sum(x*y for x,y in zip(d,g));assert a==b==direct
  return case(i,'pde-flux-identifiability','pass',dict(edges=edges,source=vv(s),observed_edges=obs,observed_flux=vv(g),observable=vv(w),actual_flux=vv(f),claim='rowspan observable despite nonunique flux'),source_dual=vv(c),observation_dual=vv(d),alternative_flux=vv(alt),observable_value=fmt(direct))
 w=[F(1)]+[F(0)]*(len(edges)-1);assert f[0]!=alt[0]
 return case(i,'pde-flux-identifiability','counterexample',dict(edges=edges,source=vv(s),observed_edges=obs,observed_flux=vv(g),observable=vv(w),actual_flux=vv(f),claim='partial conservative measurement identifies arbitrary edge flux'),alternative_flux=vv(alt),null_flow=vv(k),different_observables=vv([f[0],alt[0]]))
FUNC=[piola,density_case,bipartite,markov,differential,flux]
def main():
 cases=[];start=time.time()
 for family,fun in enumerate(FUNC):
  for j in range(300):
   i=8200+300*family+j;r=random.Random(i*820019+301231)
   try:x=fun(i,j,r)
   except Exception as e:print('FAILED',i,repr(e),flush=True);raise
   x['input_sha256']=hashlib.sha256(json.dumps(x['input'],sort_keys=True,separators=(',',':')).encode()).hexdigest();cases.append(x)
  print(family,'done',len(cases),round(time.time()-start,2),collections.Counter(x['status']for x in cases[-300:]),flush=True)
  (D/'checkpoint.json').write_text(json.dumps(cases,separators=(',',':'))+'\n')
 assert [x['id']for x in cases]==list(range(8200,10000))
 assert len({x['input_sha256']for x in cases})==1800
 (D/'cases.json').write_text(json.dumps(cases,separators=(',',':'))+'\n')
 (D/'summary.json').write_text(json.dumps(dict(total=len(cases),unique_inputs=1800,status=collections.Counter(x['status']for x in cases),by_family={f:dict(collections.Counter(x['status']for x in cases if x['family']==f))for f in sorted(set(x['family']for x in cases))},seconds=time.time()-start,exact=True),indent=2)+'\n')
if __name__=='__main__':main()
