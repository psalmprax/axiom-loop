"""Exact cross-STEM representation certification and falsification.
IDs 820..999 exclusively. Deterministic rational/complex arithmetic; each
non-admission has an explicit witness. Domain-specific checks are independent
of a proposed generalized algebra engine."""
import json,random,hashlib,collections
from pathlib import Path
from fractions import Fraction as F
import sympy as S
I=S.I;R=S.Rational
def mat(A):return [[str(A[i,j])for j in range(A.cols)]for i in range(A.rows)]
def vec(v):return [str(x)for x in v]
def Q(x):return str(S.cancel(x))
def exact(a,b):return S.simplify(a-b)==0
def eqmat(A,B):return A.shape==B.shape and all(exact(a,b)for a,b in zip(A,B))
def ri(r):return R(r.randint(-6,6),r.randint(1,4))
def randvec(r,n):return S.Matrix([ri(r)for _ in range(n)])
def randmat(r,m,n):return S.Matrix(m,n,lambda *_:ri(r))
def cmatrix(r,n,complex_=False):
 # Triangular nonorthogonal charts with nonzero exact diagonal.
 C=S.zeros(n)
 for i in range(n):
  C[i,i]=R(r.randint(1,6),r.randint(1,4))
  for j in range(i+1,n):
   C[i,j]=ri(r)+(I*ri(r)if complex_ else 0)
 return C
def adj(A):return A.conjugate().T
def inner_direct(a,b,H):
 return S.expand(sum(S.conjugate(a[i])*H[i,j]*b[j]for i in range(len(a))for j in range(len(b))))
def unit(n,i):return S.eye(n)[:,i]
def base(cid,family,inp,status,**kw):
 assert status in ('pass','refused','counterexample')
 return dict(id=cid,family=family,input=inp,status=status,**kw)

# Family A: complex inner products and metric-aware adjoints.
def metric_chart(cid,r,t):
 n=2+t%2;cx=t%3!=0
 C=cmatrix(r,n,cx)
 H=S.diag(*[R(r.randint(1,8),r.randint(1,3))for _ in range(n)])
 A=randmat(r,n,n)+(I*randmat(r,n,n)if cx else S.zeros(n))
 if t>=24:
  C[:,n-1]=C[:,0]
  k=unit(n,0)-unit(n,n-1)
  assert C*k==S.zeros(n,1) and k!=S.zeros(n,1)
  return base(cid,'metric-adjoint',dict(C=mat(C),H=mat(H),A=mat(A),field='complex'if cx else'real',claim='invertible chart'), 'refused',criterion='det(C) != 0 essential',witness_kernel=vec(k),det=str(C.det()))
 X=C.inv();G=adj(C)*H*C;B=X*A*C;D=G.inv()*adj(B)*G
 # Independent physical adjoint mapped back to chart.
 Dphys=H.inv()*adj(A)*H
 assert eqmat(D,X*Dphys*C)
 # Direct sesquilinear contraction on all coordinate basis pairs.
 checks=0
 for i in range(n):
  for j in range(n):
   u,v=unit(n,i),unit(n,j)
   assert exact(inner_direct(B*u,v,G),inner_direct(u,D*v,G))
   assert exact(inner_direct(C*u,C*v,H),inner_direct(u,v,G))
   checks+=2
 inp=dict(C=mat(C),H=mat(H),A=mat(A),field='complex'if cx else 'real')
 if t<12:
  inp['claim']='metric-aware adjoint and norm'
  u=randvec(r,n)+(I*randvec(r,n)if cx else S.zeros(n,1))
  assert exact(inner_direct(C*u,C*u,H),inner_direct(u,u,G))
  return base(cid,'metric-adjoint',inp,'pass',chart_metric=mat(G),chart_operator=mat(B),metric_adjoint=mat(D),norm=Q(inner_direct(u,u,G)),basis_pair_checks=checks,trial_vector=vec(u))
 # Naive Euclidean conjugate-transpose after nonorthogonal chart.
 wrong=adj(B);diff=adj(B)*G-G*wrong
 if diff==S.zeros(n):
  B=X*(A+S.eye(n)[:,0]*S.eye(n)[n-1,:])*C;A=C*B*X;D=G.inv()*adj(B)*G;wrong=adj(B);diff=adj(B)*G-G*wrong;inp['A']=mat(A)
 nz=[(i,j)for i in range(n)for j in range(n)if not exact(diff[i,j],0)]
 if not nz:
  # determinant/inner product preserve a non-orthogonal gain mismatch even
  # when this particular operator commutes with the metric.
  for i in range(n):
   for j in range(n):
    if not exact(G[i,j],S.eye(n)[i,j]):
     u,v=unit(n,i),unit(n,j);lhs=inner_direct(C*u,C*v,H);rhs=inner_direct(u,v,S.eye(n));assert not exact(lhs,rhs)
     inp['claim']='naive identity metric'
     return base(cid,'metric-adjoint',inp,'counterexample',witness_u=vec(u),witness_v=vec(v),physical=Q(lhs),naive=Q(rhs),correct_metric=mat(G))
  raise AssertionError('no informative nonorthogonal witness')
 i,j=nz[0];u,v=unit(n,i),unit(n,j)
 lhs=inner_direct(B*u,v,G);rhs=inner_direct(u,wrong*v,G);ok=inner_direct(u,D*v,G)
 assert exact(lhs,ok)and not exact(lhs,rhs)
 inp['claim']='naive Euclidean adjoint'
 return base(cid,'metric-adjoint',inp,'counterexample',correct_adjoint=mat(D),naive=mat(wrong),witness_u=vec(u),witness_v=vec(v),left=Q(lhs),correct_right=Q(ok),naive_right=Q(rhs),basis_pair_checks=checks)

# Family B: divergence in nonlinear coordinates and Jacobian density.
def divergence(cid,r,t):
 x,y,u,v=S.symbols('x y u v')
 a=R(r.randint(-4,4),r.randint(1,3));b=R(r.randint(1,5),r.randint(1,4))
 s=b+(u+a)**2
 P=ri(r)+ri(r)*x+ri(r)*x*y+ri(r)*y**2
 Qv=ri(r)+ri(r)*y+ri(r)*x**2+ri(r)*x*y
 if t>=25:
  s=u-a;J=S.Matrix([[1,0],[S.diff(s,u)*v,s]]);w=S.Matrix([0,1]);at={u:a,v:R(1,2)}
  assert J.subs(at)*w==S.zeros(2,1)and J.det().subs(at)==0
  return base(cid,'coordinate-divergence',dict(chart=[str(u),str(s*v)],field=[str(P),str(Qv)],point=[str(a),'1/2'],claim='valid chart at singular point'),'refused',zero_jacobian=True,kernel=vec(w))
 X=[u,s*v];J=S.Matrix(X).jacobian([u,v]);det=J.det();assert exact(det,s)
 vv=S.Matrix([P.subs({x:u,y:s*v}),Qv.subs({x:u,y:s*v})])
 W=S.simplify(J.inv()*vv);assert eqmat(J*W,vv)
 original=S.expand(S.diff(P,x)+S.diff(Qv,y)).subs({x:u,y:s*v})
 transformed=S.cancel((S.diff(det*W[0],u)+S.diff(det*W[1],v))/det)
 naive=S.cancel(S.diff(W[0],u)+S.diff(W[1],v))
 assert exact(original,transformed)
 inp=dict(chart=list(map(str,X)),jacobian=mat(J),field=[str(P),str(Qv)],domain=f'{s} > 0 for real u')
 # Independent pointwise derivative of original field by coefficient formula.
 rng=random.Random(cid+10000);checks=0
 p=S.Poly(P,x,y);q=S.Poly(Qv,x,y)
 for _ in range(5):
  U,V=ri(rng),ri(rng);Y=s.subs(u,U)*V
  direct=sum(c*i*U**(i-1)*Y**j for (i,j),c in p.terms()if i)+sum(c*j*U**i*Y**(j-1)for(i,j),c in q.terms()if j)
  assert exact(direct,transformed.subs({u:U,v:V}));checks+=1
 if t<13:
  inp['claim']='Jacobian-weighted divergence'
  return base(cid,'coordinate-divergence',inp,'pass',pullback_vector=vec(W),divergence=str(transformed),physical_direct_coefficient_checks=checks)
 # Ensure a real witness for omitted Jacobian correction. If random P=0,
 # choose P=1, recompute identity for adjusted field.
 diff=S.cancel(original-naive)
 if exact(diff,0):
  P=S.expand(P+1);vv=S.Matrix([P.subs({x:u,y:s*v}),Qv.subs({x:u,y:s*v})]);W=S.simplify(J.inv()*vv)
  original=S.expand(S.diff(P,x)+S.diff(Qv,y)).subs({x:u,y:s*v});transformed=S.cancel((S.diff(det*W[0],u)+S.diff(det*W[1],v))/det);naive=S.cancel(S.diff(W[0],u)+S.diff(W[1],v));diff=S.cancel(original-naive)
  assert exact(original,transformed);inp['field']=[str(P),str(Qv)]
 witness=None
 for U in [R(x,3)for x in range(-9,10)]:
  for V in [R(-2,3),R(1,2),R(5,3)]:
   if not exact(diff.subs({u:U,v:V}),0):witness=(U,V);break
  if witness:break
 assert witness is not None
 U,V=witness;at={u:U,v:V};correct=original.subs(at);wrong=naive.subs(at)
 # Independent direct derivative at witness from original coefficients.
 Y=s.subs(u,U)*V;p=S.Poly(P,x,y);q=S.Poly(Qv,x,y)
 direct=sum(c*i*U**(i-1)*Y**j for(i,j),c in p.terms()if i)+sum(c*j*U**i*Y**(j-1)for(i,j),c in q.terms()if j)
 assert exact(direct,correct)and not exact(correct,wrong)
 inp['claim']='naive unweighted divergence'
 return base(cid,'coordinate-divergence',inp,'counterexample',witness=vec([U,V]),correct=Q(correct),naive=Q(wrong),missing_density_term=Q(diff.subs(at)),physical_direct_coefficient_checks=checks)

# Family C: finite-volume cell measures, conservative flux incidence and energy.
def conservation(cid,r,t):
 n=4+t%3
 edges=[(j,j+1)for j in range(n-1)]+[(n-1,0),(0,2)]
 if t<20:edges+=[(0,-1),(-1,n-1)] # oriented external boundary
 B=S.zeros(n,len(edges))
 for j,(a,b)in enumerate(edges):
  if a>=0:B[a,j]+=1
  if b>=0:B[b,j]-=1
 measures=S.Matrix([R(r.randint(1,7),r.randint(1,4))for _ in range(n)])
 M=S.diag(*measures);C=cmatrix(r,n);u=randvec(r,n);dt=R(r.randint(1,5),20)
 if t>=25:
  C[:,n-1]=C[:,0];k=unit(n,0)-unit(n,n-1);assert C*k==S.zeros(n,1)
  return base(cid,'finite-volume-conservation',dict(edges=edges,cell_measures=vec(measures),chart=mat(C),claim='invertible conservative state chart'),'refused',rank=C.rank(),kernel=vec(k))
 if 20<=t<25:
  conduct=S.diag(*[R(r.randint(1,8),r.randint(1,4))for _ in edges])
  flux=conduct*B.T*u;udot=-M.inv()*B*flux
  # Direct edge differences, not matrix transpose.
  energy_edge=-sum(conduct[j,j]*(u[a]-u[b])**2 for j,(a,b)in enumerate(edges))
  energy_dot=(u.T*M*udot)[0]
  assert exact(energy_dot,energy_edge)and energy_dot<=0
  assert exact((measures.T*udot)[0],0)
  return base(cid,'finite-volume-conservation',dict(edges=edges,cell_measures=vec(measures),conductance=vec(conduct.diagonal()),u=vec(u),claim='closed diffusion energy dissipation'),'pass',mass_derivative='0',energy_derivative=Q(energy_dot),direct_edge_energy=Q(energy_edge))
 flux=randvec(r,len(edges));up=u-dt*M.inv()*B*flux
 # Independent per-cell flux ledger, explicit incoming/outgoing source.
 du=[S.Integer(0)]*n;bflux=0
 for j,(a,b)in enumerate(edges):
  if a>=0:du[a]-=dt*flux[j]/measures[a]
  else:bflux-=flux[j]
  if b>=0:du[b]+=dt*flux[j]/measures[b]
  else:bflux+=flux[j]
 assert eqmat(up-u,S.Matrix(du))
 assert exact(sum(measures[i]*(up[i]-u[i])for i in range(n))+dt*bflux,0)
 y=C*u;yp=C*up;cov=measures.T*C.inv();assert exact((cov*(yp-y))[0]+dt*bflux,0)
 inp=dict(edges=edges,cell_measures=vec(measures),C=mat(C),u=vec(u),flux=vec(flux),dt=str(dt))
 if t<10:
  inp['claim']='transported mass covector'
  return base(cid,'finite-volume-conservation',inp,'pass',transported_covector=mat(cov),boundary_flux=Q(bflux),mass_balance='0',direct_cell_update=vec(du))
 naive=sum(yp-y)+dt*bflux
 if exact(naive,0):
  # Wrong metric may accidentally agree on one event. Use explicit incorrect
  # boundary sign on a nonzero boundary flux; if zero, modify one boundary value.
  flux[len(edges)-2]+=1;up=u-dt*M.inv()*B*flux;y=C*u;yp=C*up;bflux=(S.ones(1,n)*B*flux)[0];naive=sum(yp-y)+dt*bflux;inp['flux']=vec(flux)
 assert not exact(naive,0)and exact((cov*(yp-y))[0]+dt*bflux,0)
 inp['claim']='naive sum of chart coordinates'
 return base(cid,'finite-volume-conservation',inp,'counterexample',transported_covector=mat(cov),boundary_flux=Q(bflux),correct_mass_balance='0',naive_residual=Q(naive),actual_chart_delta=vec(yp-y))

# Family D: exact stochastic contraction on shared/random latent variables.
def fracstr(a):return str(a)
def prob(r,n):
 a=[r.randint(1,9)for _ in range(n)];return [F(x,sum(a))for x in a]
def stoch(cid,r,t):
 n=2+t%3;h=2+(t//3)%2
 p=prob(r,n);K=[[[*prob(r,h)]for _ in range(n)]for _ in range(n)]
 def contract(J,K):
  return [sum((J[a][b]*K[a][b][o]for a in range(n)for b in range(n)),F(0))for o in range(h)]
 def fmt(J):return [[str(x)for x in row]for row in J]
 def kfmt(K):return [[vec(row)for row in plane]for plane in K]
 if t>=25:
  K[0][0][0]=-F(1,r.randint(2,9));K[0][0][1]=1-K[0][0][0]
  assert K[0][0][0]<0
  return base(cid,'stochastic-contraction',dict(p=vec(p),kernel=kfmt(K),claim='Markov kernel with negative entry'),'refused',negative_entry=[0,0,0,str(K[0][0][0])],criterion='nonnegative rows with exact unit mass')
 if t<10:
  # Conditional independence given a latent variable Z; correct contraction
  # sums over Z before integrating joint A,B. Marginals alone not used.
  pZ=prob(r,3);P=[prob(r,n)for _ in pZ];Qp=[prob(r,n)for _ in pZ]
  J=[[sum(pZ[z]*P[z][a]*Qp[z][b]for z in range(len(pZ)))for b in range(n)]for a in range(n)]
  direct=[sum(pZ[z]*P[z][a]*Qp[z][b]*K[a][b][o]for z in range(len(pZ))for a in range(n)for b in range(n))for o in range(h)]
  q=contract(J,K);assert q==direct and sum(q)==1
  return base(cid,'stochastic-contraction',dict(latent=vec(pZ),left_conditional=fmt(P),right_conditional=fmt(Qp),kernel=kfmt(K),claim='conditional factorization plus latent sum'),'pass',joint=fmt(J),output=vec(q),independent_direct_sum=vec(direct))
 if t<20:
  # Shared variable copy vs independent resampling: use deterministic equality
  # detector (out0=equal, out1=different), padded outputs all zero.
  K=[[[F(int((a==b)==(o==0))) if o<2 else F(0) for o in range(h)]for b in range(n)]for a in range(n)]
  # Correct K: o0 if equal, o1 otherwise.
  J=[[p[a]if a==b else F(0)for b in range(n)]for a in range(n)];QJ=[[p[a]*p[b]for b in range(n)]for a in range(n)]
  A=contract(J,K);B=contract(QJ,K);direct_same=sum(p);direct_ind=sum(x*x for x in p)
  assert A[0]==direct_same==1 and B[0]==direct_ind<1 and sum(A)==sum(B)==1
  return base(cid,'stochastic-contraction',dict(p=vec(p),kernel=kfmt(K),claim='replace shared latent copy by independent marginals'),'counterexample',correct_joint=fmt(J),independent_joint=fmt(QJ),shared_output=vec(A),independent_output=vec(B),witness_event='equal',probability_gap=str(A[0]-B[0]))
 # A reversible permutation of probability coordinates is valid if all
 # coupled axes (including masks) are transported together.
 J=[[p[a]if a==b else F(0)for b in range(n)]for a in range(n)]
 perm=list(range(n));r.shuffle(perm)
 if perm==list(range(n)):perm=perm[1:]+perm[:1]
 Jp=[[J[perm[a]][perm[b]]for b in range(n)]for a in range(n)]
 Kp=[[K[perm[a]][perm[b]]for b in range(n)]for a in range(n)]
 a=contract(J,K);b=contract(Jp,Kp);assert a==b and sum(a)==1
 return base(cid,'stochastic-contraction',dict(p=vec(p),kernel=kfmt(K),permutation=perm,claim='transport all stochastic axes together'),'pass',old_output=vec(a),new_output=vec(b),joint_mass='1')

# Family E: exact calculus, domain constraints, and underdetermined jets.
def deriv_oracle(num,den,x,q):
 # Independent formal first derivative from polynomial coefficients and
 # rational quotient rule, rather than library differentiation of expression.
 P=S.Poly(num,x);Qp=S.Poly(den,x)
 pv=sum(c*q**i for (i,),c in P.terms());qv=sum(c*q**i for(i,),c in Qp.terms());assert qv!=0
 pd=sum(i*c*q**(i-1)for(i,),c in P.terms()if i);qd=sum(i*c*q**(i-1)for(i,),c in Qp.terms()if i)
 return S.cancel((pd*qv-pv*qd)/(qv*qv))
def calculus(cid,r,t):
 x,u,e=S.symbols('x u e');a=R(r.randint(-6,6),r.randint(1,3));b=R(r.randint(1,7),r.randint(1,4));c=ri(r)
 if t<10:
  num=x**3+c*x+b;den=x*x+b;g=u**2+c*u+a
  f=num/den;comp=f.subs(x,g)
  left=S.diff(comp,u);right=S.diff(f,x).subs(x,g)*S.diff(g,u);assert exact(left,right)
  nn=S.expand(num.subs(x,g));dd=S.expand(den.subs(x,g));checks=[]
  for j in range(5):
   q=R(j-2,3);v=deriv_oracle(nn,dd,u,q);assert exact(v,left.subs(u,q));checks.append([str(q),Q(v)])
  return base(cid,'symbolic-calculus',dict(num=str(num),den=str(den),substitution=str(g),claim='domain-guarded chain rule'),'pass',derived=str(S.cancel(left)),coefficient_oracle=checks,denominator_positive_for_all_real=True)
 if t<20:
  num=S.expand((x-a)*(x+b));den=x-a
  simplified=x+b;assert S.expand(num-den*simplified)==0
  # Original undefined at removed pole, simplified defined; verify actual
  # equality and derivatives on independent rational points away from pole.
  checks=[]
  for j in range(1,6):
   q=a+R(j,4);f=num.subs(x,q)/den.subs(x,q);assert exact(f,simplified.subs(x,q));d=deriv_oracle(num,den,x,q);assert d==1;checks.append([str(q),str(f),str(d)])
  assert den.subs(x,a)==0 and num.subs(x,a)==0
  return base(cid,'symbolic-calculus',dict(numerator=str(num),denominator=str(den),claim='unguarded cancellation preserves total domain'),'counterexample',witness=str(a),source_defined=False,target_defined=True,target_value=Q(simplified.subs(x,a)),required_guard=f'x != {a}',off_pole_oracle=checks)
 if t<25:
  # Agreement of values and derivatives on a finite sample does not identify a law.
  pts=[a,a+R(1,3),a+R(4,3)];f=x*x+b*x+c;g=S.expand(f+b*S.prod((x-q)**2 for q in pts));checks=[]
  for q in pts:
   a0=deriv_oracle(f,1,x,q);a1=deriv_oracle(g,1,x,q);assert a0==a1 and exact(f.subs(x,q),g.subs(x,q));checks.append([str(q),Q(f.subs(x,q)),Q(a0)])
  witness=pts[-1]+R(2,3);gap=S.expand(g-f).subs(x,witness);assert gap!=0
  return base(cid,'symbolic-calculus',dict(f=str(f),g=str(g),sample_points=vec(pts),claim='finite equal first-jets imply globally identical equations'),'counterexample',equal_sample_jets=checks,witness=str(witness),value_gap=Q(gap))
 # sqrt(x^2) = x requires x>=0; unguarded complex branch even more subtle.
 q=-b-R(t,100);assert S.sqrt(q*q)==-q and -q!=q
 return base(cid,'symbolic-calculus',dict(expression='sqrt(x**2)',candidate='x',domain='all real x',proposed_point=str(q)),'refused',required_guard='x >= 0',source_value=str(-q),candidate_value=str(q))

# Family F: information-preserving quotient through partial linear observation.
def quotient(cid,r,t):
 m=2+t%2;n=m+2
 A=S.eye(m).row_join(randmat(r,m,n-m))
 # Mix observable coordinates with a nonorthogonal invertible matrix.
 C=cmatrix(r,m);A=C*A
 B=S.eye(n)[:,:m]*C.inv();assert A*B==S.eye(m)
 K=A.nullspace();assert len(K)==n-m
 if t>=25:
  A[m-1,:]=A[0,:];assert A.rank()<m
  return base(cid,'quadratic-identifiability',dict(observation=mat(A),declared_observed_rank=m,claim='full-row-rank quotient interface'),'refused',actual_rank=A.rank(),dependent_rows=[0,m-1],criterion='reject claiming independent coordinates')
 J=randmat(r,m,m);J=(J+J.T)/2;b=randvec(r,m);c=ri(r)
 H=A.T*J*A;l=A.T*b
 if 15<=t<25:
  k=K[t%len(K)]
  if t%2:H+=k*k.T
  else:l+=k
  # Exact witness from two points in same visible fibre.
  x0=S.zeros(n,1);x1=k
 elif t<15:x0=randvec(r,n);x1=x0+K[t%len(K)]
 def value(x):return S.expand(sum(x[i]*H[i,j]*x[j]for i in range(n)for j in range(n))+sum(l[i]*x[i]for i in range(n))+c)
 tests=[eqmat(H*k,S.zeros(n,1))and exact((l.T*k)[0],0)for k in K]
 inp=dict(observation=mat(A),quadratic_form=mat(H),linear=vec(l),constant=str(c),claim='quadratic observable descends to observed coordinates')
 assert eqmat(A*x0,A*x1)
 if t<15:
  assert all(tests)
  # Constructive quotient from any right inverse, direct scalar replay on
  # independent full vectors and arbitrary nonzero kernel perturbations.
  Hq=B.T*H*B;lq=B.T*l
  assert eqmat(H,A.T*Hq*A)and eqmat(l,A.T*lq)
  checks=[]
  for i in range(5):
   x=randvec(r,n);y=A*x;z=x+sum((ri(r)*k for k in K),S.zeros(n,1))
   v= sum(y[i]*Hq[i,j]*y[j]for i in range(m)for j in range(m))+sum(lq[i]*y[i]for i in range(m))+c
   assert exact(value(x),v)and exact(value(z),v)
   checks.append(Q(v))
  return base(cid,'quadratic-identifiability',inp,'pass',kernel_basis=[vec(k)for k in K],quotient_form=mat(Hq),quotient_linear=vec(lq),direct_fibre_checks=checks)
 assert not all(tests)and not exact(value(x0),value(x1))
 return base(cid,'quadratic-identifiability',inp,'counterexample',kernel_basis=[vec(k)for k in K],kernel_criterion=tests,witness_x=vec(x0),witness_y=vec(x1),same_observation=vec(A*x0),different_values=[Q(value(x0)),Q(value(x1))])

FUN=[metric_chart,divergence,conservation,stoch,calculus,quotient]
def main():
 out=[]
 for cid in range(820,1000):
  group=(cid-820)//30;t=(cid-820)%30
  r=random.Random(301231*1000+cid)
  try:
   case=FUN[group](cid,r,t)
  except Exception as e:
   print('UNEXPECTED FAILURE',cid,type(e).__name__,repr(e),flush=True);raise
  out.append(case)
  if (cid-819)%30==0:
   print('completed',cid,collections.Counter(z['status']for z in out[-30:]),flush=True)
   (Path(__file__).parent/'checkpoint.json').write_text(json.dumps(out,indent=2)+'\n')
 assert [c['id']for c in out]==list(range(820,1000))
 sig=[hashlib.sha256(json.dumps(c['input'],sort_keys=True).encode()).hexdigest()for c in out];assert len(set(sig))==180
 for c,s in zip(out,sig):c['input_sha256']=s
 D=Path(__file__).parent
 (D/'cases.json').write_text(json.dumps(out,indent=2)+'\n')
 count=collections.Counter(c['status']for c in out);families={f:dict(collections.Counter(c['status']for c in out if c['family']==f))for f in sorted(set(c['family']for c in out))}
 (D/'summary.json').write_text(json.dumps(dict(total=len(out),unique_inputs=len(set(sig)),status=count,by_family=families,exact_arithmetic=True,scope='representation bridge falsification, no physical claims'),indent=2)+'\n')
 print(count)
if __name__=='__main__':main()
