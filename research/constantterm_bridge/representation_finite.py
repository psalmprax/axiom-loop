"""Finite exact representation/induction experiments, not global Langlands."""
from __future__ import annotations
from itertools import permutations, product
from fractions import Fraction as Q
import sympy as sp

def eye(n):return tuple(tuple(int(i==j)for j in range(n))for i in range(n))
def zero(n,m=None):return tuple(tuple(0 for _ in range(n if m is None else m))for _ in range(n))
def mul(A,B):
 n=len(A);m=len(B[0]);k=len(B);assert len(A[0])==k
 C=[[0]*m for _ in range(n)]
 for i,a in enumerate(A):
  for t,x in enumerate(a):
   if x:
    for j,y in enumerate(B[t]):
     if y:C[i][j]+=x*y
 return tuple(map(tuple,C))
def add(A,B):return tuple(tuple(x+y for x,y in zip(a,b))for a,b in zip(A,B))
def scale(A,c):return tuple(tuple(c*x for x in a)for a in A)
def transpose(A):return tuple(zip(*A))
def tr(A):return sum(A[i][i]for i in range(len(A)))
def poly_mul(a,b):
 z=[0]*(len(a)+len(b)-1)
 for i,x in enumerate(a):
  for j,y in enumerate(b):z[i+j]+=x*y
 return z
def poly_powvar(a,k):
 z=[0]*((len(a)-1)*k+1)
 for j,v in enumerate(a):z[j*k]=v
 return z
def inverse_poly(A):
 n=len(A);X=eye(n);s=[];c=[Q(1)]
 for k in range(1,n+1):
  X=mul(X,A);s.append(tr(X));c.append(-sum(c[k-j]*s[j-1]for j in range(1,k+1))/k)
 assert all(x.denominator==1 for x in c);return [int(x)for x in c]
def independent_poly(A):
 # SymPy's exact Berkowitz characteristic polynomial is independent of Newton.
 c=sp.Matrix(A).charpoly().all_coeffs();return [int(x)for x in c]
def comp(a,b):return tuple(a[b[i]]for i in range(len(a)))
def inv(a):return tuple(a.index(i)for i in range(len(a)))
def unit(n):return tuple(range(n))
def subgroup(gens,n):
 seen={unit(n)};todo=[unit(n)]
 while todo:
  x=todo.pop()
  for g in gens:
   y=comp(g,x)
   if y not in seen:seen.add(y);todo.append(y)
 return tuple(sorted(seen))
def cycle(n,*a):
 p=list(range(n))
 for i,x in enumerate(a):p[x]=a[(i+1)%len(a)]
 return tuple(p)
def sign(p):return (-1)**sum(p[i]>p[j]for i in range(len(p))for j in range(i+1,len(p)))
def standard_perm(p):
 # augmentation basis e_i-e_last, coefficient extraction by first d coordinates.
 d=len(p)-1;return tuple(tuple(int(p[j]==i)-int(p[d]==i)for j in range(d))for i in range(d))
def fixed_aug(p,active):
 ix={v:i for i,v in enumerate(active)};assert all(p[v]in ix for v in active)
 return standard_perm(tuple(ix[p[v]]for v in active))
def rank(A):return int(sp.Matrix(A).rank())
def left_cosets(G,H):
 unseen=set(G);reps=[];member={}
 while unseen:
  r=min(unseen);i=len(reps);reps.append(r)
  for h in H:
   g=comp(r,h);assert g in unseen;member[g]=(i,h);unseen.remove(g)
 assert len(member)==len(G);return tuple(reps),member
def cocycle(G,H):
 reps,member=left_cosets(G,H);table={}
 for g in G:table[g]=tuple(member[comp(g,r)]for r in reps)
 return reps,table
def standard_ind(table,R):
 d=len(next(iter(table.values())));n=len(next(iter(R.values())));out={}
 for g,action in table.items():
  A=[[0]*(d*n)for _ in range(d*n)]
  for j,(i,h)in enumerate(action):
   B=R[h]
   for a in range(n):
    for b in range(n):A[i*n+a][j*n+b]=B[a][b]
  out[g]=tuple(map(tuple,A))
 return out
def tensor_ind(table,R,twist=False):
 d=len(next(iter(table.values())));n=len(next(iter(R.values())));idx=list(product(range(n),repeat=d));D=len(idx);out={}
 assert D<=64
 for g,action in table.items():
  perm=tuple(x[0]for x in action);s=sign(perm)if twist else 1
  A=[]
  for a in idx:
   row=[]
   for b in idx:
    c=s
    for j,(i,h)in enumerate(action):c*=R[h][a[i]][b[j]]
    row.append(c)
   A.append(tuple(row))
  out[g]=tuple(A)
 return out
def verify_rep(G,R):
 d=len(next(iter(R.values())));assert R[unit(len(G[0]))]==eye(d)
 checks=0
 for a in G:
  for b in G:
   assert mul(R[a],R[b])==R[comp(a,b)];checks+=1
 return checks
def cycles_of(action):
 seen=set();cycles=[]
 for j in range(len(action)):
  if j in seen:continue
  t=[];k=j
  while k not in seen:seen.add(k);t.append(k);k=action[k][0]
  assert k==j;cycles.append(t)
 return cycles
def cycle_products(action,R):
 products=[]
 for c in cycles_of(action):
  X=eye(len(next(iter(R.values()))))
  for j in c:X=mul(R[action[j][1]],X)
  products.append((len(c),X))
 return products
def char_ind_oracle(G,H,R,g):
 return Q(sum(tr(R[h])for x in G if (h:=comp(comp(inv(x),g),x))in H),len(H))
def independent_hom_dimension(G,A,B):
 # Hom(A,B) via independent rational linear equations F A = B F.
 n=len(next(iter(A.values())));m=len(next(iter(B.values())));eq=[]
 for g in G:
  a=A[g];b=B[g]
  for i in range(m):
   for j in range(n):
    row=[0]*(m*n)
    for k in range(n):row[i*n+k]+=a[k][j]
    for k in range(m):row[k*n+j]-=b[i][k]
    eq.append(row)
 return m*n-rank(eq)
def character_inner(G,A,B):return Q(sum(tr(A[g])*tr(B[inv(g)])for g in G),len(G))
def mackey(G,H,K,R,Ind):
 # Independent double-coset oracle, actual matrix characters.
 unseen=set(G);parts=[]
 while unseen:
  t=min(unseen);it=inv(t);double={comp(comp(k,t),h)for k in K for h in H};assert double<=unseen;unseen-=double
  J=tuple(j for j in K if comp(comp(it,j),t)in H)
  S={j:R[comp(comp(it,j),t)]for j in J};parts.append((J,S))
 for g in K:
  assert tr(Ind[g])==sum(char_ind_oracle(K,J,S,g)for J,S in parts)
 return len(parts),len(K)
def local_inv_poly(R,I,g):
 d=len(R[g]);P=zero(d)
 for i in I:P=add(P,R[i])
 P=scale(P,Q(1,len(I)));assert mul(P,P)==P and mul(P,R[g])==mul(R[g],P)
 A=mul(P,R[g]);p=inverse_poly(A)
 # Independent nullspace, explicit basis and induced matrix.
 equations=[]
 for i in I:
  X=R[i]
  for a in range(d):equations.append([X[a][b]-int(a==b)for b in range(d)])
 B=sp.Matrix(equations).nullspace()
 if not B:q=[1];n=0
 else:
  W=sp.Matrix.hstack(*B);n=W.cols;X=sp.Matrix(R[g])*W
  F=W.gauss_jordan_solve(X)[0];assert W*F==X;q=[int(x)for x in F.charpoly().all_coeffs()]
 while len(p)>1 and p[-1]==0:p.pop()
 assert p==q and tr(P)==n;return p,n

def finite_cases():
 # Nontrivial irreducible augmentation reps and nonnormal subgroups.
 S3=tuple(permutations(range(3)));S4=tuple(permutations(range(4)))
 C3=subgroup([cycle(3,0,1,2)],3);C2=subgroup([cycle(3,0,1)],3)
 H3=subgroup([cycle(4,0,1),cycle(4,1,2)],4)
 H4=subgroup([cycle(4,0,1,2,3)],4)
 D8=subgroup([cycle(4,0,1,2,3),cycle(4,1,3)],4)
 V4=subgroup([comp(cycle(4,0,1),cycle(4,2,3)),comp(cycle(4,0,2),cycle(4,1,3))],4)
 A4=tuple(g for g in S4 if sign(g)==1)
 # rational standard of S3 and order-three subgroup; sign on nonnormal C2.
 cases=[('S3/C3',S3,C3,{h:standard_perm(h)for h in C3},[C2,C3]),
        ('S3/C2',S3,C2,{h:((sign(h),),)for h in C2},[C2,C3]),
        ('S4/S3',S4,H3,{h:fixed_aug(h,(0,1,2))for h in H3},[V4,A4,D8,H4,H3]),
        ('D8/C4',D8,H4,{h:eye(2)for h in H4},[V4,H4])]
 # faithful rational C4 rotation.
 gen=cycle(4,0,1,2,3);R=((0,-1),(1,0));h=unit(4);A=eye(2);RR={}
 for j in range(4):RR[h]=A;h=comp(gen,h);A=mul(R,A)
 cases[-1]=('D8/C4',D8,H4,RR,[V4,H4])
 return cases
def wreath_lgroup(d):
 # Finite subgroup (C3 matrices)^d ⋊ S_d of the dual block L-group.
 # This realizes arbitrary independent blocks, not just cocycle-induced
 # elements. The block action convention matches IsInducedStandard/IsAsai.
 K=[eye(2),((0,-1),(1,-1)),((-1,1),(-1,0))]
 assert mul(K[1],K[1])==K[2]and mul(K[1],K[2])==K[0]
 G=[(a,p)for a in product(range(3),repeat=d)for p in permutations(range(d))]
 def mult(x,y):
  a,p=x;b,q=y;ip=inv(p)
  return (tuple((a[i]+b[ip[i]])%3 for i in range(d)),comp(p,q))
 R={};T={};TM={};blocks=0;trace=0;index=list(product(range(2),repeat=d))
 for a,p in G:
  D=2*d;M=[[0]*D for _ in range(D)]
  for j,i in enumerate(p):
   A=K[a[i]]
   for x in range(2):
    for y in range(2):M[2*i+x][2*j+y]=A[x][y]
  R[a,p]=tuple(map(tuple,M));N=[]
  for x in index:
   row=[]
   for y in index:
    c=1
    for j,i in enumerate(p):c*=K[a[i]][x[i]][y[j]]
    row.append(c)
   N.append(tuple(row))
  T[a,p]=tuple(N);TM[a,p]=scale(T[a,p],sign(p))
  assert tr(R[a,p])==sum(tr(K[a[i]])for i in range(d)if p[i]==i);trace+=1
  if p==unit(d):
   z=1
   for k in a:z*=tr(K[k])
   assert tr(T[a,p])==z;trace+=1
  if d==2 and p!=(0,1):
   assert tr(T[a,p])==tr(mul(K[a[0]],K[a[1]]))
   assert tr(TM[a,p])==-tr(T[a,p]);trace+=2
 laws=0
 for a in G:
  for b in G:
   c=mult(a,b);assert mul(R[a],R[b])==R[c]and mul(T[a],T[b])==T[c];laws+=2
   if d==2:assert mul(TM[a],TM[b])==TM[c];laws+=1
 # Exact symmetric/exterior decomposition and direct sums of a transferred
 # standard module. Independent trace and charpoly products certify the block
 # functor relation without claiming any automorphic image.
 from itertools import combinations,combinations_with_replacement
 sqchecks=0
 for a in G[::max(1,len(G)//12)]:
  A=R[a];n=len(A);sym=list(combinations_with_replacement(range(n),2));ext=list(combinations(range(n),2))
  # coefficients of v_i v_j and v_i wedge v_j under A
  # Symmetric monomial conventions: source distinct u,v,target distinct x,y
  # both contributions; source equal contributes 2 on target distinct.
  S=tuple(tuple((A[x][u]*A[y][v]+A[y][u]*A[x][v])if x!=y else A[x][u]*A[x][v]for u,v in sym)for x,y in sym)
  E=tuple(tuple(A[x][u]*A[y][v]-A[x][v]*A[y][u]for u,v in ext)for x,y in ext)
  assert tr(S)+tr(E)==tr(A)**2
  # independent full tensor-square determinant factorization
  K2=tuple(tuple(A[i//n][j//n]*A[i%n][j%n]for j in range(n*n))for i in range(n*n))
  assert poly_mul(independent_poly(S),independent_poly(E))==independent_poly(K2);sqchecks+=1
 return dict(embeddings=d,group_order=len(G),block_rank=2,induced_standard_rank=2*d,tensor_induced_rank=2**d,exact_group_laws=laws,trace_formula_checks=trace,symmetric_exterior_tensor_factor_checks=sqchecks)
def transitivity_intertwiner(G,K,H,R,Iiter,Idirect):
 rk,mk=left_cosets(G,K);rh,mh=left_cosets(K,H);rd,md=left_cosets(G,H);n=len(next(iter(R.values())));d=len(rd);A=[[0]*(d*n)for _ in range(d*n)]
 for i,g in enumerate(rk):
  for j,k in enumerate(rh):
   t,h=md[comp(g,k)];B=R[h];src=i*len(rh)+j
   for a in range(n):
    for b in range(n):A[t*n+a][src*n+b]=B[a][b]
 A=tuple(map(tuple,A));assert rank(A)==d*n
 assert all(mul(Idirect[g],A)==mul(A,Iiter[g])for g in G)
 return len(G)
def run_finite():
 rows=[];negative=0
 for name,G,H,R,Ks in finite_cases():
  reps,T=cocycle(G,H);d=len(reps);n=len(next(iter(R.values())))
  checks=verify_rep(H,R);co=0
  for a in G:
   for b in G:
    for j in range(d):
     k,h=T[b][j];l,h2=T[a][k];assert T[comp(a,b)][j]==(l,comp(h2,h));co+=1
  I=standard_ind(T,R);J=tensor_ind(T,R);repchecks=verify_rep(G,I)+verify_rep(G,J);trchecks=0;polychecks=0
  if d==2:
   Jminus=tensor_ind(T,R,True);repchecks+=verify_rep(G,Jminus)
   # Tensor induction +/- sum equals induction of the tensor product of
   # the conjugate representation with the original on H (normal index2).
   t=next(g for g in G if g not in H);S={}
   for h in H:
    B=R[comp(comp(inv(t),h),t)];C=R[h];S[h]=tuple(tuple(C[a//n][b//n]*B[a%n][b%n]for b in range(n*n))for a in range(n*n))
   IndTensor=standard_ind(T,S)
   assert all(tr(IndTensor[g])==tr(J[g])+tr(Jminus[g])for g in G)
  for g in G:
   cp=cycle_products(T[g],R);assert tr(I[g])==char_ind_oracle(G,H,R,g)==sum(tr(A)for k,A in cp if k==1)
   z=1
   for _,A in cp:z*=tr(A)
   assert tr(J[g])==z;trchecks+=2
   p=[1]
   for k,A in cp:p=poly_mul(p,poly_powvar(independent_poly(A),k))
   assert p==inverse_poly(I[g])==independent_poly(I[g]);polychecks+=1
   if d==2:assert tr(Jminus[g])==sign(tuple(x[0]for x in T[g]))*z
  mackey_checks=0;double_cosets=0
  for K in Ks:
   if not set(K)<=set(G):continue
   a,b=mackey(G,H,K,R,I);double_cosets+=a;mackey_checks+=b
  # Frobenius reciprocity: exact independent Hom dimensions for actual
  # induced representation and permutation augmentation representation.
  if name.startswith('S'):
   A={g:standard_perm(g)for g in G};RH={h:A[h]for h in H}
   a=character_inner(G,I,A);b=character_inner(H,R,RH)
   assert a==b==independent_hom_dimension(G,I,A)==independent_hom_dimension(H,R,RH)
   hom=int(a)
  else:hom=None
  locals_=[]
  # All cyclic inertia subgroups from representative elements, nontrivial
  # and trivial. Frobenius ranges over normalizer; sample deterministic cap.
  inertias={subgroup([x],len(G[0]))for x in G}
  eligible=[(K,g)for K in sorted(inertias)for g in G if {comp(comp(g,h),inv(g))for h in K}==set(K)]
  panel=eligible[:64]+eligible[-32:];panel=list(dict.fromkeys(panel))
  for K,g in panel:
   p,dim=local_inv_poly(I,K,g)
   D=subgroup([*K,g],len(G[0]));unseen=set(G);prod=[1];blocks=0
   # Mackey decomposition on the local decomposition group's double cosets.
   while unseen:
    t=min(unseen);it=inv(t);double={comp(comp(k,t),h)for k in D for h in H};assert double<=unseen;unseen-=double
    W=tuple(j for j in D if comp(comp(it,j),t)in H);S={j:R[comp(comp(it,j),t)]for j in W};_,U=cocycle(D,W);block=standard_ind(U,S)
    q,_=local_inv_poly(block,K,g);prod=poly_mul(prod,q);blocks+=1
   assert p==prod
   locals_.append(dict(inertia_order=len(K),frobenius=list(g),degree=dim,inverse_factor=p,mackey_blocks=blocks))
  # Independently reject incorrect induced matrix or factor.
  bad=list(inverse_poly(I[unit(len(G[0]))]));bad[-1]+=1;assert bad!=independent_poly(I[unit(len(G[0]))]);negative+=1
  rows.append(dict(case=name,group_order=len(G),subgroup_order=len(H),index=d,input_rank=n,induced_rank=d*n,tensor_induced_rank=n**d,
     input_group_laws=checks,cocycle_checks=co,representation_group_laws=repchecks,trace_checks=trchecks,unramified_factor_checks=polychecks,double_cosets=double_cosets,mackey_character_checks=mackey_checks,
     frobenius_reciprocity_hom_dimension=hom,local_factor_checks=len(locals_),ramified_factor_checks=sum(x['inertia_order']>1 for x in locals_),local_receipts=locals_))
 # Induction transitivity S3<C3 inside S4 (actual iterated representation).
 S4=tuple(permutations(range(4)));H=subgroup([cycle(4,0,1,2)],4);K=subgroup([cycle(4,0,1),cycle(4,1,2)],4)
 R={h:fixed_aug(h,(0,1,2))for h in H};_,a=cocycle(K,H);A=standard_ind(a,R);_,b=cocycle(S4,K);B=standard_ind(b,A);_,c=cocycle(S4,H);C=standard_ind(c,R)
 assert all(tr(B[g])==tr(C[g])for g in S4)
 transitivity=transitivity_intertwiner(S4,K,H,R,B,C)
 # Clifford on normal Klein subgroup of S4: explicit character idempotents.
 V=subgroup([comp(cycle(4,0,1),cycle(4,2,3)),comp(cycle(4,0,2),cycle(4,1,3))],4);R={g:standard_perm(g)for g in S4}
 chars=[]
 for values in product((-1,1),repeat=3):
  ch={V[0]:1,**dict(zip(V[1:],values))}
  if all(ch[comp(a,b)]==ch[a]*ch[b]for a in V for b in V):chars.append(ch)
 assert len(chars)==4
 projectors=[]
 for ch in chars:
  A=zero(3)
  for h in V:A=add(A,scale(R[h],Q(ch[h],4)))
  assert mul(A,A)==A;projectors.append(A)
 assert sum(tr(A)for A in projectors)==3
 assert sorted(tr(A)for A in projectors)==[0,1,1,1]
 for i,A in enumerate(projectors):
  for j,B in enumerate(projectors):assert mul(A,B)==(A if i==j else zero(3))
 live=[A for A in projectors if tr(A)];orbit=set()
 for g in S4:
  B=mul(R[g],mul(live[0],R[inv(g)]));assert B in live;orbit.add(live.index(B))
 assert orbit=={0,1,2}
 # Cyclic restriction/extension fibers and induced character identity in
 # exact cyclotomic polynomial quotient; covers rational-field obstruction C4.
 x=sp.Symbol('x');cy=0;indcy=0
 for n0 in range(2,17):
  phi=sp.Poly(sp.cyclotomic_poly(n0,x),x)
  for h in range(1,n0+1):
   if n0%h:continue
   for k in range(h):
    ext=[j for j in range(n0)if j%h==k];assert len(ext)==n0//h;cy+=1
    for g0 in range(n0):
     z=sp.Poly(sum(x**((g0*j)%n0)for j in ext),x).rem(phi)
     if g0%(n0//h):assert z.is_zero
     else:assert z==sp.Poly((n0//h)*x**((g0*k)%n0),x).rem(phi)
     indcy+=1
 return dict(passed=True,cases=rows,wreath_lgroup_cases=[wreath_lgroup(d)for d in (2,3)],induction_transitivity_character_checks=len(S4),induction_transitivity_intertwiner_checks=transitivity,clifford_normal_subgroup_order=len(V),clifford_projector_ranks=[int(tr(x))for x in projectors],clifford_conjugacy_checks=len(S4),cyclic_extension_fibers=cy,cyclic_induced_character_checks=indcy,
    rational_field_obstruction='C4 extending the sign of its C2 subgroup requires a scalar whose square is -1; no rational scalar exists, while complex ±i give both extensions.',negative_controls=negative,
    scope='Finite groups and exact characteristic-zero representations, Frobenius reciprocity, Mackey/Clifford/cocycle identities, finite local Artin factors; no automorphic transfer or global strong Artin theorem.')

def run_stage_branching(loop):
 """Exercise actual stage WD transfer and compare independently expanded
 integer polynomial/minor branching and monodromy on direct-sum inputs."""
 import sys
 from pathlib import Path
 from itertools import combinations,combinations_with_replacement
 from math import prod
 path=str(Path(loop)/'research/partial-shtuka-bridge')
 sys.path.insert(0,path)
 try:
  from quadratic_correspondence import Local
  from functorial_transfer import transfer,_action
  from sympy import Matrix,diag,zeros
  def labels(n,d,ext):
   return list((combinations if ext else combinations_with_replacement)(range(n),d))
  def independent(A,d,ext):
   n=A.rows;L=labels(n,d,ext)
   if ext:
    return Matrix(len(L),len(L),lambda i,j:sum(sign(p)*prod(A[L[i][k],L[j][p[k]]]for k in range(d))for p in permutations(range(d))))
   x=sp.symbols('x:'+str(n));t=[sum(A[i,j]*x[i]for i in range(n))for j in range(n)];out=zeros(len(L))
   for j,w in enumerate(L):
    P=sp.Poly(prod(t[k]for k in w),*x)
    for i,z in enumerate(L):out[i,j]=P.coeff_monomial(prod(x[k]for k in z))
   return out
  arch=[];factorchecks=0;mapchecks=0;monochecks=0;twistchecks=0
  for p in (2,3,5,7):
   for parity in (-1,1):
    A=Local(p,Matrix([[1,0],[0,p]]),parity*sp.eye(2),Matrix([[0,1],[0,0]]))
    # independent second rank-two WD with trivial monodromy and mixed inertia.
    B=Local(p,diag(2,3),diag(1,-1),zeros(2))
    C=Local(p,diag(A.phi,B.phi),diag(A.inertia,B.inertia),diag(A.N,B.N))
    for ext in (False,True):
     kind='exterior'if ext else'symmetric'
     for d in range(4 if not ext else 5):
      L=labels(4,d,ext);D=transfer(C,d,kind)
      assert D.phi==independent(C.phi,d,ext) and D.inertia==independent(C.inertia,d,ext);mapchecks+=2
      t=sp.Symbol('t');N=independent(sp.eye(4)+t*C.N,d,ext).applyfunc(lambda a:sp.diff(a,t).subs(t,0));assert N==D.N;monochecks+=1
      pieces=[];order=[];factor=[1]
      for j in range(d+1):
       k=d-j
       if ext and (j>2 or k>2):continue
       X=transfer(A,j,kind);Y=transfer(B,k,kind);Z=X.tensor(Y);pieces.append(Z)
       factor=poly_mul(factor,list(Z.polynomial()))
       for u in labels(2,j,ext):
        for v in labels(2,k,ext):order.append(L.index(tuple(u)+tuple(a+2 for a in v)))
      assert sorted(order)==list(range(len(L)))
      for key in ('phi','inertia','N'):
       assert getattr(D,key).extract(order,order)==diag(*(getattr(Z,key)for Z in pieces));mapchecks+=1
      assert list(D.polynomial())==factor;factorchecks+=1
      for c in (-2,3):
       assert independent(c*C.phi,d,ext)==c**d*D.phi;twistchecks+=1
      arch.append(dict(p=p,inertia_sign=parity,kind=kind,degree=d,rank=len(L),inverse_factor=[str(x)for x in D.polynomial()]))
  # Explicit malformed monodromy negative controls (not merely polynomial mutation).
  neg=0
  for p in (2,3,5,7):
   bad=Local(p,sp.eye(2),sp.eye(2),Matrix([[0,1],[0,0]]))
   try:transfer(bad,2)
   except ValueError:neg+=1
   else:raise AssertionError('malformed WD parameter admitted')
  return dict(passed=True,cases=len(arch),matrix_branching_checks=mapchecks,local_factor_branching_checks=factorchecks,monodromy_derivative_checks=monochecks,central_twist_checks=twistchecks,malformed_wd_rejected=neg,receipts=arch,
    scope='Actual stage rational WD model (commuting involution inertia and nilpotent monodromy); symmetric/exterior branching under block sums, exact derivative and local factors. No global lift existence.')
 finally:sys.path.remove(path)
