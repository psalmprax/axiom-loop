"""Integral local/global gluing certificate, independent integer-minor oracle."""
import json, random, math, itertools, hashlib
from pathlib import Path
import sympy as sp
from sympy.matrices.normalforms import smith_normal_decomp
P=Path(__file__).parent
def arr(A):return [[int(x) for x in A.row(i)] for i in range(A.rows)]
def mat(a):return sp.Matrix(a)
def cat(A,B):return A.row_join(B)
def product(seq):return math.prod(seq)
def schn(A):
 D,S,T=smith_normal_decomp(A,domain=sp.ZZ)
 assert S*A*T==D and abs(S.det())==1 and abs(T.det())==1
 r=sum(D[i,i]!=0 for i in range(min(D.shape)))
 ds=[abs(int(D[i,i])) for i in range(r)]
 assert all(b%a==0 for a,b in zip(ds,ds[1:]))
 inv=S.inv()
 sat=inv[:,:r]
 basis=sat*sp.diag(*ds) if r else sp.zeros(A.rows,0)
 # Reconstruct the original column lattice via diagonal relation.
 assert basis==sat*sp.diag(*ds) if r else basis.cols==0
 return ds,sat,basis,T[:,r:]
def coords(B,A):
 if B.cols==0:
  assert A==sp.zeros(A.rows,A.cols);return sp.zeros(0,A.cols)
 X=B.gauss_jordan_solve(A)[0]
 assert all(x.q==1 for x in X) and B*X==A
 return X
def divis(A):
 return schn(A)[0]
def quotient(B,A):
 X=coords(B,A);d=divis(X);assert len(d)==B.cols
 return d
def intsec(A,B):
 # Kernel of integral [A,-B] from right Smith basis, mapped into A.
 N=schn(cat(A,-B))[3]
 X=A*N[:A.cols,:]
 return schn(X)[2]
def invdict(L,M):
 _,A,_,_=schn(L);_,B,_,_=schn(M)
 I=intsec(A,B);J=intsec(L,M)
 H=cat(A,B);_,C,Hbasis,_=schn(H)
 K=cat(L,M)
 groups={'A_L':quotient(A,L),'B_M':quotient(B,M),'I_J':quotient(I,J),
 'H_K':quotient(Hbasis,K),'C_H':quotient(C,H),'C_K':quotient(C,K)}
 assert product(groups['A_L'])*product(groups['B_M'])==product(groups['I_J'])*product(groups['H_K'])
 assert product(groups['C_K'])==product(groups['H_K'])*product(groups['C_H'])
 return groups,dict(A=arr(A),B=arr(B),I=arr(I),J=arr(J),H=arr(Hbasis),C=arr(C))
def bareiss(a):
 # Independent fraction-free determinant using Python integers only.
 a=[row[:] for row in a];n=len(a);sign=1;prev=1
 if n==0:return 1
 for k in range(n-1):
  p=next((i for i in range(k,n)if a[i][k]),None)
  if p is None:return 0
  if p!=k:a[k],a[p]=a[p],a[k];sign=-sign
  pivot=a[k][k]
  for i in range(k+1,n):
   for j in range(k+1,n):
    numer=a[i][j]*pivot-a[i][k]*a[k][j]
    assert numer%prev==0
    a[i][j]=numer//prev
   a[i][k]=0
  prev=pivot
 return sign*a[-1][-1]
def oracle(X):
 # gcd of all k-minors, not library Smith or rational linear solve.
 a=arr(X);n,m=X.shape;prev=1;d=[];count=0
 for k in range(1,min(n,m)+1):
  gcd=0
  for rows in itertools.combinations(range(n),k):
   for cols in itertools.combinations(range(m),k):
    g=abs(bareiss([[a[i][j]for j in cols]for i in rows]));count+=1
    gcd=math.gcd(gcd,g)
  if not gcd:break
  assert gcd%prev==0;d.append(gcd//prev);prev=gcd
 assert all(b%a==0 for a,b in zip(d,d[1:]))
 return d,count
def unimod(n,rng):
 U=sp.eye(n)
 for _ in range(2*n+3):
  i,j=rng.sample(range(n),2);v=rng.choice([-2,-1,1,2])
  U[i,:]+=v*U[j,:]
  if rng.random()<.2:U.row_swap(i,j)
 assert abs(U.det())==1
 return U
def setup(case,kind='valid',variant=0):
 rng=random.Random(761000+case)
 d=rng.choice([2,3,4,5,6,7,8,9,10,12]);k=rng.choice([x for x in range(1,d)if math.gcd(x,d)==1])
 a,b,c,f=[rng.randint(1,6)for _ in range(4)];u,v=[rng.randint(-5,5)for _ in range(2)]
 # Direct-sum extra axes independent of the shared e1; unused ambient axis tests saturation.
 extra=case%3;ambient=3+extra+(case%2);A=sp.zeros(ambient,2+(extra>0));B=sp.zeros(ambient,2+(extra>1))
 A[0,0]=1;A[1,1]=1;B[0,0]=1;B[1,1]=k;B[2,1]=d
 if extra:A[3,2]=1
 if extra==2:B[4,2]=1
 LA=sp.Matrix([[a,u],[0,b]]);MB=sp.Matrix([[c,v],[0,f]])
 if kind=='counter':
  # Both independent cohorts have same groups except C/K. d even and k odd.
  d=2*(case%5+1);k=1;B[1,1]=k;B[2,1]=d
  a,b,c,f,u,v=(2,1,2,1,0,0) if variant==0 else (1,2,2,1,0,0)
  LA=sp.Matrix([[a,u],[0,b]]);MB=sp.Matrix([[c,v],[0,f]])
 if extra:LA=sp.diag(LA,rng.randint(1,3))
 if extra==2:MB=sp.diag(MB,rng.randint(1,3))
 # Force extra factors to odd order in counterexamples to preserve 2-primary discrepancy.
 if kind=='counter':
  if extra:LA[-1,-1]=1
  if extra==2:MB[-1,-1]=1
 L=A*LA;M=B*MB
 # H has analytic basis e1,e2,d*e3, plus direct-sum independent axes.
 H=sp.zeros(ambient,3+extra);C=sp.zeros(ambient,3+extra)
 for i in range(3+extra):H[i,i]=d if i==2 else 1;C[i,i]=1
 # Independent direct coordinates of K relative to H and C.
 HK=cat(L,M);HK[2,:]=HK[2,:]/d
 CK=cat(L,M)
 CH=H[:3+extra,:]
 oracle_inputs={'A_L':LA,'B_M':MB,'I_J':sp.Matrix([[math.lcm(a,c)]]),'H_K':HK[:3+extra,:],'C_H':CH,'C_K':CK[:3+extra,:]}
 expected={};checks=0
 for key,T in oracle_inputs.items():
  expected[key],m=oracle(T);checks+=m
 U=unimod(ambient,rng);UL=unimod(L.cols,rng);UM=unimod(M.cols,rng)
 data=dict(d=d,k=k,a=a,b=b,c=c,f=f,u=u,v=v,extra=extra,ambient=ambient,variant=variant,L=arr(U*L*UL),M=arr(U*M*UM),ambient_basis=arr(U),left_generator_basis=arr(UL),right_generator_basis=arr(UM),direct_models={k:arr(v)for k,v in oracle_inputs.items()})
 return U*L*UL,U*M*UM,expected,checks,data
def factors(d):
 return {int(p):int(v)for p,v in sp.factorint(d).items()}
def local_sizes(G):
 primes=sorted(set(p for d in G.values()for x in d for p in factors(x)))
 out={}
 for p in primes:
  h={k:[factors(x).get(p,0)for x in d]for k,d in G.items()}
  length={k:sum(v)for k,v in h.items()}
  assert length['A_L']+length['B_M']==length['I_J']+length['H_K']
  assert length['C_K']==length['H_K']+length['C_H']
  e=max((max(x,default=0)for x in h.values()),default=0)
  # quotient/p^r quotient cardinality; independent of p-adic basis.
  sizes={k:[p**sum(min(r,v) for v in x)for r in range(1,e+1)]for k,x in h.items()}
  out[str(p)]={'length':length,'quotient_sizes_p_power':sizes}
 return out
def nontriv(d):return [x for x in d if x>1]
def one(i):
 kind='valid'if i<600 else 'tampered'if i<620 else 'counter'
 L,M,expect,checks,inp=setup(i,kind)
 g,b=invdict(L,M);assert g==expect,(i,g,expect)
 local=local_sizes(g)
 out={'id':i,'input':inp,'smith':g,'certificate_bases':b,'independent_minor_count':checks,'prime_local':local}
 if kind=='valid':out['status']='pass';return out
 if kind=='tampered':
  # Keep dimensions/rational rank; perturb one nonzero Smith factor or claim one lower p exponent.
  t={k:v[:]for k,v in g.items()};key=['A_L','B_M','I_J','H_K','C_H','C_K'][i%6];t[key][-1]*=2+(i%3)
  # Certificate admission verifies literal normal forms, not only rank.
  accepted=t==expect;assert not accepted
  out.update(status='refused',tampered_claim=t,reason='same ranks, altered integral invariant rejected by independent literal minors');return out
 L2,M2,e2,c2,in2=setup(i,kind,1);g2,b2=invdict(L2,M2);assert g2==e2
 # Same individual groups (remove unit factors), but total extension differs.
 assert all(nontriv(g[k])==nontriv(g2[k])for k in g if k!='C_K'),(i,g,g2)
 assert nontriv(g['C_K'])!=nontriv(g2['C_K'])
 out.update(status='counterexample',paired_input=in2,paired_smith=g2,paired_certificate_bases=b2,paired_prime_local=local_sizes(g2),independent_minor_count=checks+c2,reason='same abstract side groups do not determine the integral sum extension')
 return out
def main():
 rows=[]
 for i in range(480,640):
  try:z=one(i)
  except Exception as e:z={'id':i,'input':{'deterministic_seed':761000+i},'status':'failed','error':repr(e)}
  rows.append(z)
  if len(rows)%20==0:print(i,{k:sum(x['status']==k for x in rows)for k in ('pass','refused','counterexample','failed')},flush=True)
 f=P/'cases.json';f.write_text(json.dumps(rows,indent=2));assert len(rows)==160 and all(x['status']!='failed'for x in rows)
 print('TOTAL',sum(x['independent_minor_count']for x in rows),flush=True)
if __name__=='__main__':main()
