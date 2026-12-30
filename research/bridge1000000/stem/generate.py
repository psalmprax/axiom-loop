"""Million-case campaign STEM slice IDs820000..999999, 180000 cases.
Exact integer-scaled arithmetic; all input diversity affects actual maps/data.
Streams compact gzip JSONL; no floating tolerance."""
import json,gzip,hashlib,time,random,collections,itertools
from pathlib import Path
from math import gcd
D=Path(__file__).parent
def case(i,f,status,inp,**proof):return dict(id=i,family=f,input=inp,status=status,**proof)
def sub(A,B):return [a-b for a,b in zip(A,B)]
def add(A,B):return [a+b for a,b in zip(A,B)]
def scale(A,k):return [x*k for x in A]
def mm2(A,B):return [A[0]*B[0]+A[1]*B[2],A[0]*B[1]+A[1]*B[3],A[2]*B[0]+A[3]*B[2],A[2]*B[1]+A[3]*B[3]]
def tr2(A):return [A[0],A[2],A[1],A[3]]
I=[1,0,0,1];X=[0,1,1,0];Z=[1,0,0,-1]
def effect(K):
 o=[0]*4
 for A in K:o=add(o,mm2(tr2(A),A))
 return o
def action(K,A):
 o=[0]*4
 for B in K:o=add(o,mm2(mm2(B,A),tr2(B)))
 return o
def sqp(m):return m*m-1,2*m,m*m+1
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def matvec(A,v):return [A[0]*v[0]+A[1]*v[1],A[2]*v[0]+A[3]*v[1]]
def reduce_frac(a,b):
 z=gcd(a,b);return [a//z,b//z]

def diff_constraints(i,j,r):
 n=4+j%3;m=j+2;p=[0,m]+[r.randint(-m,m)for _ in range(n-2)]
 edges=[]
 for u in range(n):
  v=(u+1)%n;d=p[v]-p[u]
  if j<15000:l=d-r.randrange(1,8);h=d+r.randrange(1,8)
  elif j<25000:h=d-1;l=h-r.randrange(2,8)
  else:l=d-r.randrange(1,8);h=d+r.randrange(1,8)
  edges.append([u,v,l,h])
 if j>=25000:
  edges[0][2]=edges[0][3]+m;assert edges[0][2]>edges[0][3]
  return case(i,'simultaneous-difference-constraints','refused',dict(n=n,intervals=edges,claim='valid closed difference interval'),bad_edge=0)
 if j<15000:
  # Extra path constraints share all latent variables, actual feasible p.
  for u,v in [(0,2),(1,3)]:
   d=p[v]-p[u];edges.append([u,v,d-r.randrange(1,7),d+r.randrange(1,7)])
  assert all(l<=p[v]-p[u]<=h for u,v,l,h in edges)
  return case(i,'simultaneous-difference-constraints','pass',dict(n=n,intervals=edges,claim='joint graph interval feasibility'),potential=p)
 # Every direct closed interval is nonempty and every length-2 cycle
 # using an edge and its reverse has nonnegative cost; directed ring fails.
 assert all(l<=h for u,v,l,h in edges)
 assert sum(e[3]for e in edges)==-n
 return case(i,'simultaneous-difference-constraints','counterexample',dict(n=n,intervals=edges,claim='pairwise consistency implies simultaneous feasibility'),negative_cycle=list(range(n))+[0],upper_sum=-n)

def row_alloc(D,total,r):
 x=r.randrange(total+1);y=r.randrange(D-total+1);return [x,total-x,y,D-total-y]
def compose(P,Q):return [[sum(P[i][k]*Q[k][j]for k in range(4))for j in range(4)]for i in range(4)]
def block(P):return [[p[0]+p[1],p[2]+p[3]]for p in P]
def mul_small(A,B):return [[sum(A[i][k]*B[k][j]for k in range(2))for j in range(2)]for i in range(2)]
def markov(i,j,r):
 m=j+2;D=4*m+11;E=3*m+13
 P=[row_alloc(D,(2*m+3)if k<2 else(m+1),r)for k in range(4)]
 Q=[row_alloc(E,(m+4)if k<2 else(2*m+5),r)for k in range(4)]
 if j>=25000:
  Q[0][0]=-m;return case(i,'composed-markov-observation','refused',dict(P=P,Q=Q,D=D,E=E,partition=[0,0,1,1],claim='two stochastic kernels'),negative_entry=['Q',0,0,-m])
 if j<15000:
  B,C=block(P),block(Q);R=mul_small([B[0],B[2]],[C[0],C[2]]);H=block(compose(P,Q))
  assert H==[R[0],R[0],R[1],R[1]]
  return case(i,'composed-markov-observation','pass',dict(P=P,Q=Q,D=D,E=E,partition=[0,0,1,1],claim='both stages and composite exact quotient'),quotients=[B[0],B[2],C[0],C[2]],composite_quotient=R,composite_denominator=D*E)
 if j%2==0:
  # Break first-stage lumpability, second kernel resets class distribution.
  P[1]=row_alloc(D,2*m+4,r);Q=[row_alloc(E,m+4,r)for k in range(4)]
  B=block(P);H=block(compose(P,Q));assert B[0]!=B[1]and len({tuple(x)for x in H})==1
  return case(i,'composed-markov-observation','counterexample',dict(P=P,Q=Q,D=D,E=E,partition=[0,0,1,1],claim='terminal lumpability implies intermediate observation closure'),initial_point_states=[0,1],intermediate_aggregates=[B[0],B[1]],terminal_aggregates=[H[0],H[1]])
 # First stage is identity, hence lumpable, but second not; no blind
 # quotient composition if second does not preserve the coarse interface.
 P=[[D*int(a==b)for b in range(4)]for a in range(4)]
 Q[1]=row_alloc(E,m+5,r);H=block(compose(P,Q));assert H[0]!=H[1]
 return case(i,'composed-markov-observation','counterexample',dict(P=P,Q=Q,D=D,E=E,partition=[0,0,1,1],claim='first-stage lumpability suffices for arbitrary second kernel'),initial_point_states=[0,1],terminal_aggregates=[H[0],H[1]])

def instrument(i,j,r):
 m=j+2;a,b,da=sqp(m);c,d,dc=sqp(2+j%13);den=da*dc
 K=[[scale(I,a*c),scale(Z,a*d)],[scale(X,b*dc)]]
 assert add(effect(K[0]),effect(K[1]))==scale(I,den*den)
 if j>=25000:
  K[1][0]=scale(K[1][0],2);assert add(effect(K[0]),effect(K[1]))!=scale(I,den*den)
  return case(i,'instrument-observation-equivalence','refused',dict(instrument=K,denominator=den,claim='complete instrument'),completeness_residual=sub(add(effect(K[0]),effect(K[1])),scale(I,den*den)))
 if j<15000:
  u,v,du=sqp(3+j%19);G,H=K[0]
  # Orthogonal mixing of hidden Kraus labels within outcome0.
  L=[[add(scale(G,u),scale(H,v)),add(scale(G,-v),scale(H,u))],[scale(K[1][0],du)]]
  den2=den*du
  assert add(effect(L[0]),effect(L[1]))==scale(I,den2*den2)
  # Complete complex-linear process identity on all ordered matrix units.
  for o in range(2):
   for j0 in range(4):
    E=[int(k==j0)for k in range(4)]
    assert scale(action(K[o],E),den2*den2)==scale(action(L[o],E),den*den)
  return case(i,'instrument-observation-equivalence','pass',dict(K=K,L=L,den_K=den,den_L=den2,claim='same per-outcome instrument under hidden Kraus mixing'),matrix_units_checked=8,effects_equal=True,complete=True)
 L=[[A[:]for A in row]for row in K]
 if j%2==0:
  o=0;L[o]=[mm2(X,A)for A in L[o]];v=[1,0];w=[1,0]
 else:
  o=1;L[o]=[mm2(Z,A)for A in L[o]];v=[1,1];w=[1,1]
 assert all(effect(K[k])==effect(L[k])for k in range(2))
 z0=sum(dot(w,matvec(A,v))**2 for A in K[o]);z1=sum(dot(w,matvec(A,v))**2 for A in L[o]);norm=den*den*dot(v,v)*dot(w,w)
 assert z0!=z1 and z0>=0 and z1>=0
 return case(i,'instrument-observation-equivalence','counterexample',dict(K=K,L=L,den_K=den,den_L=den,claim='equal POVM effects imply equal posterior instrument'),outcome=o,input_state=v,future_projector_vector=w,joint_future_probabilities=[reduce_frac(z0,norm),reduce_frac(z1,norm)],effects_equal=True)

# Affine x translation and nonlinear triangular y-shear; exact chart loops.
def comp(T,U):
 a,b,c,d=T;e,f,g,h=U
 return [a+e,b+f,c+g+2*b*e,d+h+c*e+b*e*e]
def inv(T):
 a,b,c,d=T;return [-a,-b,2*b*a-c,-b*a*a+c*a-d]
def point(T,x):
 a,b,c,d=T;u,v=x;return [u+a,v+b*u*u+c*u+d]
def chart_loop(i,j,r):
 m=j+2
 if j>=25000:
  T=[-m-1,r.randrange(1,7),r.randrange(-5,6),r.randrange(-5,6)];p=[1,0];y=point(T,p);assert 0<=p[0]<=m and y[0]<0
  return case(i,'nonlinear-chart-anchor','refused',dict(T=T,source_x_domain=[0,m],target_x_domain=[0,m],witness=p,claim='composition valid on declared overlap'),mapped_point=y)
 gs=[[m,r.randrange(1,7),r.randrange(-7,8),r.randrange(-9,10)],[r.randrange(-9,10),r.randrange(1,7),r.randrange(-7,8),r.randrange(-9,10)],[r.randrange(-9,10),r.randrange(1,7),r.randrange(-7,8),r.randrange(-9,10)]]
 ts=[comp(inv(gs[1]),gs[0]),comp(inv(gs[2]),gs[1]),comp(inv(gs[0]),gs[2])]
 if j>=15000:ts[2][3]+=m
 loop=comp(ts[2],comp(ts[1],ts[0]))
 iv=[inv(T)for T in ts];assert all(comp(A,B)==[0,0,0,0]and comp(B,A)==[0,0,0,0]for A,B in zip(ts,iv))
 if j<15000:
  assert loop==[0,0,0,0];return case(i,'nonlinear-chart-anchor','pass',dict(charts=gs,transitions=ts,claim='honest atlas loop and scalar anchor preservation'),transition_inverses=iv,loop_coefficients=loop)
 # A translation holonomy has identity tangent and even preserves derivative
 # d(x²+y), but is not an identity coordinate map or anchored scalar.
 assert loop==[0,0,0,m]
 p=[r.randrange(-5,6),r.randrange(-5,6)];s=point(loop,p)
 assert p!=s
 return case(i,'nonlinear-chart-anchor','counterexample',dict(transitions=ts,claim='pairwise inverse and identity loop tangent imply same anchored scalar'),transition_inverses=iv,loop_coefficients=loop,witness=p,mapped_point=s,scalar_difference=(s[0]**2+s[1])-(p[0]**2+p[1]))

def divergence(edges,f,n):
 b=[0]*n
 for (u,v,l,h),a in zip(edges,f):b[u]+=a;b[v]-=a
 return b
def cut(edges,b,S):
 inside=set(S)
 need=sum(b[u]for u in inside);lo=sum(l for u,v,l,h in edges if u in inside and v not in inside)-sum(h for u,v,l,h in edges if u not in inside and v in inside)
 hi=sum(h for u,v,l,h in edges if u in inside and v not in inside)-sum(l for u,v,l,h in edges if u not in inside and v in inside)
 return lo,need,hi
def flow(i,j,r):
 m=j+2;n=5
 if j>=25000:
  es=[[0,1,m+1,m],[1,2,0,m],[2,3,0,m],[3,4,0,m],[4,0,0,m]]
  return case(i,'pde-capacity-cut','refused',dict(n=n,edges=es,source=[0]*n,claim='well-defined capacity network'),bad_edge=0)
 if j<15000:
  es=[];f=[]
  for u,v in [(0,1),(1,2),(2,3),(3,4),(4,0),(0,3),(2,0),(1,4)]:
   x=m+r.randrange(0,20) if not es else r.randrange(0,20);l=max(0,x-r.randrange(0,6));h=x+r.randrange(1,10);es.append([u,v,l,h]);f.append(x)
  b=divergence(es,f,n);assert sum(b)==0
  return case(i,'pde-capacity-cut','pass',dict(n=n,edges=es,source=b,claim='simultaneous conservative flux under capacities'),feasible_flux=f)
 # Two subregions with ample local internal capacities but narrow cut.
 n=4;M=4*m
 es=[[0,1,0,M],[1,0,0,M],[2,3,0,M],[3,2,0,M],[1,2,0,m],[3,0,0,m]]
 b=[m,m,-m,-m]
 assert all(l<=x<=h for l,x,h in (cut(es,b,[k])for k in range(n)))
 l,w,h=cut(es,b,[0,1]);assert w>h
 return case(i,'pde-capacity-cut','counterexample',dict(n=n,edges=es,source=b,claim='local cell capacity balances imply global conservative flux'),cut=[0,1],cut_interval=[l,h],required_flux=w)

def poly2(A,t):return A[0]*t*t+A[1]*t+A[2]
def coeff2(y):
 a,b,c=y;return [c-2*b+a,4*b-3*a-c,2*a]
def candidates(nodes,mags):
 out=set()
 for signs in itertools.product((-1,1),repeat=3):
  v=[s*y for s,y in zip(signs,mags[:3])]
  if v[0]<=0:continue
  C=coeff2(v)
  if all(abs(poly2(C,t))==2*m for t,m in zip(nodes,mags)):out.add(tuple(C))
 return sorted(out)
def polynomial(i,j,r):
 m=j+5
 if j>=25000:
  return case(i,'polynomial-magnitude-identifiability','refused',dict(nodes=[0,1,2,2],magnitudes=[1,m,3,4],degree_bound=2,claim='single-valued polynomial matches observations'),duplicate_node=2,inconsistent_values=[3,4])
 if j<15000:
  A=[2*r.randrange(-5,6),2*r.randrange(-8,9),2*r.randrange(1,9)];nodes=[0,1,2,3,m];mags=[abs(poly2(A,t))//2 for t in nodes]
  cs=candidates(nodes,mags);assert cs==[tuple(A)]
  return case(i,'polynomial-magnitude-identifiability','pass',dict(nodes=nodes,magnitudes=mags,degree_bound=2,anchor='f(0)>0',claim='five magnitude samples plus sign anchor identify polynomial'),unique_doubled_coefficients=A,feasible_candidates=1)
 # p−q vanishes at 0,1 and p+q vanishes at 2,3, yet neither equal
 # nor global sign; anchor shared and nonzero.
 c=m;d=r.randrange(1,11)
 P=[c,-c,0];Q=[d,-5*d,6*d];A=add(P,Q);B=sub(Q,P)
 nodes=[0,1,2,3];mags=[abs(poly2(A,t))//2 for t in nodes]
 assert all(abs(poly2(A,t))==abs(poly2(B,t))==2*y for t,y in zip(nodes,mags))and A[2]==B[2]>0
 assert abs(poly2(A,m+1))!=abs(poly2(B,m+1))
 return case(i,'polynomial-magnitude-identifiability','counterexample',dict(nodes=nodes,magnitudes=mags,degree_bound=2,anchor='f(0)>0',heldout=m+1,claim='four magnitude samples and sign anchor identify quadratic'),candidate_doubled_coefficients=[A,B],heldout_doubled_values=[poly2(A,m+1),poly2(B,m+1)])
FUN=[diff_constraints,markov,instrument,chart_loop,flow,polynomial]
def main():
 start=time.monotonic();counts=collections.Counter();fam={};seen=set();tmp=D/'cases.jsonl.gz.tmp'
 with gzip.open(tmp,'wt',compresslevel=3,encoding='utf-8')as f:
  for k,fun in enumerate(FUN):
   c=collections.Counter()
   for j in range(30000):
    i=820000+k*30000+j;r=random.Random(i*820019+301231)
    try:x=fun(i,j,r)
    except Exception as e:print('FAILED',i,repr(e),flush=True);raise
    sha=hashlib.sha256(json.dumps(x['input'],sort_keys=True,separators=(',',':')).encode()).digest()
    assert sha not in seen;seen.add(sha);x['input_sha256']=sha.hex()
    f.write(json.dumps(x,separators=(',',':'))+'\n');counts[x['status']]+=1;c[x['status']]+=1
   f.flush();fam[fun.__name__]=dict(c);print(k,len(seen),round(time.monotonic()-start,2),c,flush=True)
 assert len(seen)==180000;tmp.replace(D/'cases.jsonl.gz')
 (D/'summary.json').write_text(json.dumps(dict(total=len(seen),unique_inputs=len(seen),status=counts,by_family=fam,exact=True,seconds=time.monotonic()-start),indent=2)+'\n')
if __name__=='__main__':main()
