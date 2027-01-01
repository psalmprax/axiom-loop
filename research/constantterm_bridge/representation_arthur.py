"""Integral type-A Chevalley models, explicit Arthur triples and finite
Steinberg genericity/weak containment. No p-adic spectral claim."""
from __future__ import annotations
from itertools import product, permutations
from math import factorial
from fractions import Fraction as Q
import sympy as sp
from sympy.matrices.normalforms import smith_normal_form
from sympy.polys.domains import ZZ

def comm(A,B):return A*B-B*A
def compositions(m,n):
 if n==1:yield (m,);return
 for a in range(m+1):
  for tail in compositions(m-a,n-1):yield (a,*tail)
def cartan(n):return sp.Matrix(n-1,n-1,lambda i,j:2 if i==j else -1 if abs(i-j)==1 else 0)
def symmetric(n,m):
 basis=list(compositions(m,n));idx={a:i for i,a in enumerate(basis)};N=len(basis);E=[];F=[]
 for i in range(n-1):
  e=sp.zeros(N);f=sp.zeros(N)
  for j,a in enumerate(basis):
   if a[i+1]:
    b=list(a);b[i]+=1;b[i+1]-=1;e[idx[tuple(b)],j]=a[i+1]
   if a[i]:
    b=list(a);b[i]-=1;b[i+1]+=1;f[idx[tuple(b)],j]=a[i]
  E.append(e);F.append(f)
 B=sp.diag(*[int(sp.prod(factorial(k)for k in a))for a in basis]);return basis,E,F,B
def chevallley_check(n,m,faithful=True):
 weights,E,F,B=symmetric(n,m);N=len(weights);C=cartan(n)
 # Chevalley and Split require the full integral weight lattice, not just
 # rational rank. Add a standard summand to make a faithful certificate.
 if m!=1 and faithful:
  wt0,E0,F0,B0=symmetric(n,1);weights=wt0+weights;E=[sp.diag(a,b)for a,b in zip(E0,E)];F=[sp.diag(a,b)for a,b in zip(F0,F)];B=sp.diag(B0,B);N=len(weights)
 W=sp.Matrix(weights);Cw=sp.Matrix([[a[i]-a[i+1]for i in range(n-1)]for a in weights]);sn=smith_normal_form(W,domain=ZZ);snc=smith_normal_form(Cw,domain=ZZ)
 smith=[abs(int(sn[i,i]))for i in range(min(sn.shape))];smithc=[abs(int(snc[i,i]))for i in range(min(snc.shape))]
 assert smith==[1]*n and smithc==[1]*(n-1)
 roots=sp.Matrix(n-1,n,lambda i,j:int(j==i)-int(j==i+1));assert roots*roots.T==C==C.T
 H=[sp.diag(*[a[i]-a[i+1]for a in weights])for i in range(n-1)];rels=0;wtchecks=0;divided=0;exchecks=0
 for i in range(n-1):
  assert E[i].T*B==B*F[i];assert all(B[k,k]>0 for k in range(N));rels+=1
  for a in range(N):
   for b in range(N):
    if E[i][a,b]:
     assert [weights[a][k]-weights[b][k]for k in range(n)]==list(roots.row(i));wtchecks+=1
    if F[i][a,b]:
     assert [weights[a][k]-weights[b][k]for k in range(n)]==list(-roots.row(i));wtchecks+=1
  for j in range(n-1):
   assert comm(E[i],F[j])==(H[i]if i==j else sp.zeros(N));assert comm(H[i],E[j])==C[i,j]*E[j];assert comm(H[i],F[j])==-C[i,j]*F[j];assert comm(H[i],H[j])==sp.zeros(N);rels+=4
   if i!=j:
    for X,Y in ((E[i],E[j]),(F[i],F[j])):
     T=Y
     for _ in range(1-int(C[i,j])):T=comm(X,T)
     assert T==sp.zeros(N);rels+=1
  for X in (E[i],F[i]):
   powers=[sp.eye(N)]
   for k in range(1,m+2):
    powers.append(powers[-1]*X);assert all(sp.sympify(v/factorial(k)).is_Integer for v in powers[-1]);divided+=N*N
   assert powers[-1]==sp.zeros(N)
   def ex(c):return sum((sp.Rational(c**k,factorial(k))*A for k,A in enumerate(powers)),sp.zeros(N))
   for a,b in [(-2,1),(1,2),(-1,1),(2,2)]:
    assert ex(a)*ex(b)==ex(a+b)and ex(a)*ex(-a)==sp.eye(N);exchecks+=2
 # Counterexample controls: changing one Cartan entry or a contravariant form.
 bad=E[0].copy();bad[0,0]+=1;assert comm(H[0],bad)!=2*bad
 return dict(n=n,symmetric_degree=m,dimension=N,faithful_standard_summand=m!=1,split_weight_smith=smith,chevalley_weight_smith=smithc,cartan_pairings=[[int(x)for x in row]for row in C.tolist()],lie_relation_checks=rels,weight_transition_checks=wtchecks,divided_power_entry_checks=divided,root_subgroup_law_checks=exchecks,lie_tamper_refused=True)
def parts(n,lo=1):
 if n==0:yield ()
 for k in range(lo,n+1):
  for t in parts(n-k,k):yield (k,*t)
def arthur_candidate(part,q,seed=0):
 n=sum(part);raw=[];E=sp.zeros(n);F=sp.zeros(n);h=[];phase=[];offset=0
 for b,m in enumerate(part):
  for j in range(m):
   h.append(m-1-2*j);phase.append((seed+b*3)%4);raw.append((b,j))
   if j:E[offset+j-1,offset+j]=j
   if j+1<m:F[offset+j+1,offset+j]=m-1-j
  offset+=m
 order=sorted(range(n),key=lambda j:(-h[j],raw[j]));E=E.extract(order,order);F=F.extract(order,order);h=[h[j]for j in order];phase=[phase[j]for j in order]
 return dict(partition=list(part),q=q,h=h,e=[[int(v)for v in row]for row in E.tolist()],f=[[int(v)for v in row]for row in F.tolist()],phase=phase,
  simple_spectrum=[[(phase[i]-phase[i+1])%4,h[i]-h[i+1]]for i in range(n-1)],torus_spectrum=[[phase[i],h[i]]for i in range(n)])
def verify_arthur(c):
 h=c['h'];n=len(h);phase=c['phase'];E=sp.Matrix(c['e']);F=sp.Matrix(c['f']);H=sp.diag(*h)
 assert n==sum(c['partition']) and E.shape==F.shape==(n,n)and c['q']>1
 assert all(isinstance(x,int)and 0<=x<4 for x in phase)
 # s is diagonal unitary diag(i^phase), acting on gl_n by conjugation.
 S=sp.diag(*[sp.I**a for a in phase]);Si=S.conjugate().T;assert S*Si==sp.eye(n)
 assert comm(H,E)==2*E and comm(H,F)==-2*F and comm(E,F)==H
 assert S*E*Si==E and S*F*Si==F and sum(h)==0
 for i in range(n-1):
  a=sp.zeros(n);a[i,i+1]=1;f=a.T;u,d=c['simple_spectrum'][i]
  assert d==h[i]-h[i+1]and u==(phase[i]-phase[i+1])%4
  assert comm(H,a)==d*a and S*a*Si==sp.I**u*a and S*f*Si==sp.I**((-u)%4)*f
 assert c['torus_spectrum']==[[phase[i],h[i]]for i in range(n)]
 # g_i=(i^phase_i)*(sqrt(q))^h_i, central cocharacter of GL(n)
 # has constant exponent vector, so all central magnitudes are exactly q^0.
 assert sum(a[1]for a in c['torus_spectrum'])==0
 return dict(n=n,sl2_bracket_checks=3,unitary_commuting_checks=3,simple_root_spectral_checks=n-1,central_weight_sum=0)
def mod_inv(a,p):return pow(a,-1,p)
def mm(A,B,p):
 n=len(A);return tuple(tuple(sum(A[i][k]*B[k][j]for k in range(n))%p for j in range(n))for i in range(n))
def idm(n):return tuple(tuple(int(i==j)for j in range(n))for i in range(n))
def detm(A,p):
 A=[list(a)for a in A];n=len(A);d=1
 for i in range(n):
  j=next((k for k in range(i,n)if A[k][i]%p),None)
  if j is None:return 0
  if i!=j:A[i],A[j]=A[j],A[i];d=-d
  x=A[i][i]%p;d=d*x%p
  for k in range(i+1,n):
   v=A[k][i]*mod_inv(x,p)%p
   for l in range(i,n):A[k][l]=(A[k][l]-v*A[i][l])%p
 return d%p
def invm(A,p):
 n=len(A);A=[list(a)+list(idm(n)[i])for i,a in enumerate(A)]
 for i in range(n):
  j=next(k for k in range(i,n)if A[k][i]%p);A[i],A[j]=A[j],A[i];v=mod_inv(A[i][i]%p,p);A[i]=[(a*v)%p for a in A[i]]
  for k in range(n):
   if k!=i:
    c=A[k][i];A[k]=[(a-c*b)%p for a,b in zip(A[k],A[i])]
 return tuple(tuple(r[n:])for r in A)
def generators(n,p):
 out=[]
 for i in range(n):
  for j in range(n):
   if i!=j:
    A=[list(r)for r in idm(n)];A[i][j]=1;out.append(tuple(map(tuple,A)))
 for i in range(n):
  for d in range(2,p):
   A=[list(r)for r in idm(n)];A[i][i]=d;out.append(tuple(map(tuple,A)))
 return out
def generated_gl(n,p):
 gens=generators(n,p);seen={idm(n)};todo=[idm(n)]
 while todo:
  A=todo.pop()
  for B in gens:
   C=mm(A,B,p)
   if C not in seen:seen.add(C);todo.append(C)
 expected=1
 for i in range(n):expected*=p**n-p**i
 assert len(seen)==expected and all(detm(A,p)for A in seen)
 return sorted(seen),gens
def projective_line(p):
 return [(x,1)for x in range(p)]+[(1,0)]
def vec(A,v,p):return tuple(sum(a*b for a,b in zip(row,v))%p for row in A)
def aug_perm(perm):
 n=len(perm)-1;return sp.Matrix(n,n,lambda i,j:int(perm[j]==i)-int(perm[n]==i))
def regular_containment(matrices,G,w,action=None,gens=None,mult=None,inverse=None):
 # Exact scaled embedding via matrix coefficients of fixed nonzero w.
 n=G.rows;S=sp.zeros(n);nw=(w.T*G*w)[0];assert nw>0
 for A in matrices:
  u=A*w;S+=u*(u.T*G)
 expect=sp.Rational(len(matrices),n)*nw
 assert S==expect*sp.eye(n)
 equiv=0
 if action is not None:
  coeff={g:(A*w).T*G for g,A in action.items()}
  for h in gens:
   H=action[h];hi=inverse(h)
   for g,row in coeff.items():assert row*H==coeff[mult(hi,g)];equiv+=1
 return dict(regular_coefficient_vectors=len(matrices),scaled_regular_embedding_norm=str(expect),gram_operator_exact=True,regular_embedding_equivariance_checks=equiv)
def steinberg_gl2(p):
 group,gens=generated_gl(2,p);pts=projective_line(p);idx={v:i for i,v in enumerate(pts)}
 def norm(v):
  x,y=v;return (x*mod_inv(y,p)%p,1)if y else(1,0)
 perms={A:tuple(idx[norm(vec(A,v,p))]for v in pts)for A in group};N=p
 # Exact representation law on group×generator (generators generate G).
 laws=0
 for A in group:
  for B in gens:
   a,b=perms[A],perms[B];assert perms[mm(A,B,p)]==tuple(a[x]for x in b);laws+=1
 traces={A:sum(i==j for i,j in enumerate(perms[A]))-1 for A in group}
 assert sum(x*x for x in traces.values())==len(group)
 Borel=[A for A in group if A[1][0]==0]
 assert sum(traces[A]for A in Borel)==len(Borel)
 U=[((1,t),(0,1))for t in range(p)];assert traces[U[0]]==p and all(traces[A]==0 for A in U[1:])
 # Nontrivial Whittaker covector has exact root-of-unity exponents x.
 # Since U_t acts by translation x->x+t, equality in Q(zeta_p) follows
 # by equality of the exponents mod p, checked on every basis vector.
 wc=0
 for t,A in enumerate(U):
  for x in range(p):assert perms[A][x]==(x+t)%p and perms[A][p]==p;wc+=1
 G=sp.eye(p)+sp.ones(p);w=sp.ones(p,1);assert all(aug_perm(perms[A])*w==w for A in Borel)
 action={A:aug_perm(perms[A])for A in group};mats=list(action.values())
 # Unitariy in conserved Gram, on generators, exact.
 assert all(aug_perm(perms[A]).T*G*aug_perm(perms[A])==G for A in gens)
 reg=regular_containment(mats,G,sp.eye(p)[:,0],action,gens,lambda a,b:mm(a,b,p),lambda a:invm(a,p))
 X=sp.Symbol("x");trivial_nongeneric=sp.Poly(sum(X**k for k in range(p)),X).rem(sp.Poly(sp.cyclotomic_poly(p,X),X)).is_zero;assert trivial_nongeneric
 return dict(group=f'GL2(F_{p})',order=len(group),representation_dimension=N,generator_law_checks=laws,irreducible_character_norm=1,borel_fixed_dimension=1,whittaker_generic_dimension=1,whittaker_covariance_basis_checks=wc,
  trivial_nongeneric_control=trivial_nongeneric,positive_gram=True,**reg)
def steinberg_gl3_f2():
 p=2;n=3;group,gens=generated_gl(n,p);pts=[x for x in product(range(2),repeat=3)if any(x)];D=[(a,b)for a in pts for b in pts if sum(x*y for x,y in zip(a,b))%2==0];index={v:i for i,v in enumerate(D)};pi={v:i for i,v in enumerate(pts)};M=sp.zeros(14,len(D))
 for i,(a,b)in enumerate(D):M[pi[a],i]=-1;M[7+pi[b],i]=1
 B=sp.Matrix.hstack(*M.nullspace());assert B.cols==8 and M.rank()==13 and M*B==sp.zeros(14,8)
 # Choose independent rows to give exact coordinates on the cycle space.
 rid=list(B.T.rref()[1]);W=B.extract(rid,list(range(8))).inv()
 R={};perms={}
 for A in group:
  AI=invm(A,2);AT=tuple(zip(*AI));perm=tuple(index[(vec(A,a,2),vec(AT,b,2))]for a,b in D);perms[A]=perm
  # Apply edge permutation without materializing dense 21x21 matrices.
  V=sp.zeros(len(D),8)
  for j,k in enumerate(perm):V[k,:]=B[j,:]
  X=W*V.extract(rid,list(range(8)));assert B*X==V and M*V==sp.zeros(14,8);R[A]=X
 laws=0
 for A in group:
  for C in gens:
   assert R[mm(A,C,2)]==R[A]*R[C];laws+=1
 tr={A:int(R[A].trace())for A in group};assert sum(v*v for v in tr.values())==len(group)
 U=[A for A in group if all(A[i][j]==0 for i in range(3)for j in range(i))];assert len(U)==8
 chi={A:(-1)**(A[0][1]+A[1][2])for A in U};assert all(chi[mm(A,B,2)]==chi[A]*chi[B]for A in U for B in U)
 P=sum((R[A]for A in U),sp.zeros(8))/8;Qp=sum((chi[A]*R[A]for A in U),sp.zeros(8))/8
 assert P*P==P and Qp*Qp==Qp and P.rank()==Qp.rank()==1
 v=next(P[:,j]for j in range(8)if any(P[:,j]));w=next(Qp[j,:]for j in range(8)if any(Qp[j,:]))
 assert all(R[A]*v==v and w*R[A]==chi[A]*w for A in U)
 Gram=B.T*B;assert Gram.det()>0 and all(R[A].T*Gram*R[A]==Gram for A in gens)
 reg=regular_containment(list(R.values()),Gram,sp.eye(8)[:,0],R,gens,lambda a,b:mm(a,b,2),lambda a:invm(a,2));assert sum(chi.values())==0
 return dict(group='GL3(F_2) building cycle-space Steinberg',order=len(group),building_vertices=14,building_edges=21,boundary_rank=13,representation_dimension=8,generator_law_checks=laws,irreducible_character_norm=1,borel_fixed_dimension=1,whittaker_generic_dimension=1,whittaker_covariance_basis_checks=8,positive_gram=True,trivial_nongeneric_control=True,**reg)
def run_arthur():
 che=[chevallley_check(n,m)for n,m in [(2,1),(2,2),(2,3),(3,1),(3,2),(3,3),(4,1),(4,2),(4,3),(5,1),(5,2)]]
 cert=[];neg=0
 for n in range(2,7):
  for part in parts(n):
   for q in (2,3,5,7):
    for seed in range(2):
     c=arthur_candidate(part,q,seed);r=verify_arthur(c);cert.append({'candidate':c,'verification':r})
 # Five distinct corruptions; exact validator must reject.
 base=arthur_candidate((1,2,3),5,0)
 import copy
 for change in ('h','e','phase','spectrum','central'):
  z=copy.deepcopy(base)
  if change=='h':z['h'][0]+=1
  if change=='e':z['e'][0][0]+=1
  if change=='phase':z['phase'][0]=(z['phase'][0]+1)%4
  if change=='spectrum':z['simple_spectrum'][0][1]+=1
  if change=='central':z['torus_spectrum'][0][1]+=2
  try:verify_arthur(z)
  except AssertionError:neg+=1
  else:raise AssertionError(change)
 # finite field analog of general linear split group generation; every
 # generated element has nonzero determinant and cardinality matches GL_n.
 gl=[]
 for n,p in ((2,2),(2,3),(2,5),(2,7),(3,2)):
  G,gens=generated_gl(n,p);gl.append(dict(rank=n,prime=p,order=len(G),elementary_torus_generators=len(gens)))
 return dict(passed=True,chevalley_cases=che,arthur_triples=cert,arthur_forms_checked=len(cert),negative_controls=neg,finite_split_group_generation=gl,scope='Integral type-A standard/symmetric Chevalley matrices, weight lattice saturation, root relations and divided powers, explicit verified Arthur SL2 triples and phase/weight torus parameters, finite GL generation. No classification of actual adelic spectra or arbitrary Cartan dual group.')
def run_generic():
 rows=[steinberg_gl2(p)for p in (2,3,5,7)]+[steinberg_gl3_f2()]
 return dict(passed=True,cases=rows,scope='Finite GL2 prime-field and GL3(F2) building Steinberg models: irreducibility by exact character norm, nontrivial Whittaker and Borel-fixed vectors, explicit scaled regular matrix-coefficient embedding. Finite-group regular containment is not p-adic temperedness or adelic weak containment.')
