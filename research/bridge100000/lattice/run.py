"""16k mathematically distinct exact cases; independent saturation, ambient
membership and metric Cauchy-Binet oracle. No prior full-rank case reused."""
import sys,json,time,random,hashlib,copy,itertools,math
from pathlib import Path
from embedded_atlas import *
PTH=Path(__file__).parent
def uni(n,rng):
 # Maintain exact inverse independently under primitive integer row operations.
 U=eye(n);V=eye(n)
 for _ in range(n+5):
  i,j=rng.sample(range(n),2);k=rng.choice((-4,-3,-2,-1,1,2,3,4))
  U[i]=[x+k*y for x,y in zip(U[i],U[j])]
  for l in range(n):V[l][j]-=k*V[l][i]
  if rng.randrange(5)==0:
   U[i],U[j]=U[j],U[i]
   for l in range(n):V[l][i],V[l][j]=V[l][j],V[l][i]
 assert mm(U,V)==eye(n) and mm(V,U)==eye(n)
 return U,V
def direct_idx(G,r):
 # Independent gcd-maximal-minor index, no HNF or source-coordinate inverse.
 v=0;c=0
 for ids in combinations(range(len(G[0])),r):
  v=gcd(v,abs(bareiss(cols(G,ids))));c+=1
  if v==1:break
 return v,c
def direct_mem(G,z,r,idx):
 v,c=direct_idx(cat(G,[[x]for x in z]),r)
 return v==idx,c
def sat_oracle(P):
 # Primitive lattice iff gcd maximal rank minors = 1.
 n=len(P);r=len(P[0]);g=0;c=0;piv=None;det=None
 for ids in combinations(range(n),r):
  m=bareiss([P[i]for i in ids]);c+=1;g=gcd(g,abs(m))
  if m and piv is None:piv=ids;det=m
  if g==1:break
 return g,piv,det,c
def direct_coords(P,z,piv,det):
 # Independent row-submatrix Cramer's rule, verifies full ambient vector.
 # Does not use witness T or factor-chart membership.
 r=len(P[0]);A=[P[i][:]for i in piv];vals=[]
 for j in range(r):
  C=[a[:]for a in A]
  for i,k in enumerate(piv):C[i][j]=z[k]
  u=bareiss(C)
  if u%det:return None
  vals.append(u//det)
 return vals if mv(P,vals)==z else None
def gram_oracle(B,F,w,D):
 # Cauchy-Binet weighted minors of independent metric square-root chart F.
 A=mm(F,B);n=len(A);r=len(A[0]);v=0;ct=0
 for ids in combinations(range(n),r):
  z=bareiss([A[i]for i in ids]);v+=z*z*prod(w[i]for i in ids);ct+=1
 return Fraction(v,D**(2*r)),ct
def make(id):
 rng=random.Random(384009+id);n=3+id%3;r=1+rng.randrange(min(3,n-1));U,V=uni(n,rng)
 P=cols(U,range(r));T=V[:r];F,_=uni(n,rng);w=[rng.randint(1,7)for _ in range(n)]
 M=mm(tr(F),[[w[i]*v for v in row]for i,row in enumerate(F)])
 ps=rng.sample([2,3,5],1+(id%3==0));f={p:rng.randint(1,2)for p in ps};N=prod(p**a for p,a in f.items())
 D=rng.choice([1,2,3,5,7,11,13,17,19,23,29,31])*rng.randint(1,23)
 ds=[prod(p**rng.randint(0,a)for p,a in f.items())for _ in range(r)]
 # Local charts are extracted from a known diagonal-index lattice with
 # independent coordinate and generator mixes. r=1 special unit charts.
 if r>1:
  A,_=uni(r,rng);W,_=uni(r,rng)
 else:A=[[rng.choice([-1,1])]];W=[[1]]
 H=mm(mm(A,[[ds[i]*int(i==j)for j in range(r)]for i in range(r)]),W)
 ls=[]
 for p,a in f.items():
  m=p**a;ls.append({'p':p,'a':a,'generators':mod(H,m)})
 return rng,{'P':P,'T':T,'N':N,'D':D,'locals':ls,'M':M,'claimed_gram':mm(mm(tr(P),M),P)},H,F,w,U,V
def verify(d,res,F,w,rng,source=None):
 P,T,M,N,D,ls=(d[k]for k in ('P','T','M','N','D','locals'));n=len(P);r=len(P[0]);H=res['chart_hnf'];B=res['ambient_numerator_basis']
 g,piv,dt,c=sat_oracle(P);assert g==1 and piv is not None
 # Source coordinates from independent projection: check all ambient basis columns.
 for j in range(r):
  y=direct_coords(P,[B[i][j]for i in range(n)],piv,dt);assert y==[H[i][j]for i in range(r)]
 assert B==mm(P,H)
 idx=abs(bareiss(H));assert idx==res['index_in_saturation']
 if source is not None:
  assert idx==abs(bareiss(source));assert all(tri_member(H,q)for q in tr(source))
 GG=[]
 for z,l in zip(ls,res['locals']):
  m=z['p']**z['a'];G=cat(scalar(eye(r),m),z['generators']);v,j=direct_idx(G,r);c+=j;assert v==l['index'];GG.append((G,v))
  for col in tr(H):
   ok,j=direct_mem(G,col,r,v);c+=j;assert ok
 assert idx==prod(v for _,v in GG)
 # Direct weighted determinant oracle via Cauchy-Binet, no Gram matrix determinant.
 vol,j=gram_oracle(B,F,w,D);c+=j;assert str(vol)==res['squared_covolume']
 # Independent entrywise Gram using metric factor F and diagonal weights w.
 FB=mm(F,B);G=[[sum(w[k]*FB[k][i]*FB[k][j]for k in range(n))for j in range(r)]for i in range(r)]
 assert G==res['lattice_gram_numerator']
 probes=[];yes=no=off=0
 for mode in range(3):
  if mode==0:z=mv(B,[rng.randint(-3,3)for _ in range(r)])
  elif mode==1:z=mv(P,[rng.randint(-2*N,2*N)for _ in range(r)])
  else:z=[rng.randint(-10,10)for _ in range(n)]
  y=direct_coords(P,z,piv,dt);ok=y is not None
  if y is None:off+=1
  else:
   for G,v in GG:
    o,j=direct_mem(G,y,r,v);c+=j;ok&=o
  assert member(d,res,z)==ok
  yes+=ok;no+=not ok;probes.append([z,ok])
 return c,yes,no,off,probes
def covariance(d,res,rng):
 # Actual chart transformation in GL_r(Z), metric pullback congruence.
 n=len(d['P']);r=len(d['P'][0])
 if r>1:U,V=uni(r,rng)
 else:U=V=[[-1]]
 x=copy.deepcopy(d);x['P']=mm(d['P'],U);x['T']=mm(V,d['T']);x['claimed_gram']=mm(mm(tr(U),d['claimed_gram']),U)
 x['locals']=[{**a,'generators':mod(mm(V,a['generators']),a['p']**a['a'])}if len(a['generators'][0]) else copy.deepcopy(a)for a in d['locals']]
 z=reconstruct(x);assert z['index_in_saturation']==res['index_in_saturation'] and z['squared_covolume']==res['squared_covolume']
 Hin=mm(U,z['chart_hnf']);assert all(tri_member(res['chart_hnf'],v)for v in tr(Hin)) and abs(bareiss(Hin))==res['index_in_saturation']
 return {'basis_transform':U,'transported_hnf':z['chart_hnf'],'volume_equal':True}
def case(id):
 rng,d,source,F,w,U,V=make(id);n=len(d['P']);r=len(d['P'][0])
 if 58000<=id<60000:
  # Truly independently chosen local chart generators, incl zero local modules.
  for j,z in enumerate(d['locals']):
   m=z['p']**z['a'];k=(id+j)%(r+2);z['generators']=[[rng.randrange(m)for _ in range(k)]for _ in range(r)]
  source=None
 if 60000<=id<62000:
  k=id%5;label=''
  if k==0:d['T'][0][0]+=1;label='tampered left inverse'
  elif k==1:
   d['P']=[[v*2 if j==0 else v for j,v in enumerate(row)]for row in d['P']]
   d['claimed_gram']=mm(mm(tr(d['P']),d['M']),d['P']);label='nonprimitive saturation'
  elif k==2:d['claimed_gram'][0][0]+=1;label='tampered Gram'
  elif k==3:d['M'][0][0]=0;d['claimed_gram']=mm(mm(tr(d['P']),d['M']),d['P']);label='non-positive metric'
  else:d['locals'].pop();label='omitted prime'
  # Ensure first control actually changes TP, even if P[0] zero.
  if k==0 and mm(d['T'],d['P'])==eye(r):
   j=next(j for j in range(n)if d['P'][j][0]);d['T'][0][j]+=1
  try:reconstruct(d);raise AssertionError('tamper admitted')
  except Refused as e:
   if k==1:assert sat_oracle(d['P'])[0]>1
   if k==3:assert bareiss([d['M'][0][:1]])<=0
   return {'id':id,'input':d,'status':'refused','tamper':label,'reason':str(e)}
 if id>=62000:
  res=reconstruct(d);c,yes,no,off,probe=verify(d,res,F,w,rng,source)
  altered=copy.deepcopy(d)
  if id%2==0:
   # Different primitive ambient span, identical abstract coordinate atlas.
   ids=list(range(r-1))+[r];altered['P']=cols(U,ids);altered['T']=[V[j]for j in ids];altered['claimed_gram']=mm(mm(tr(altered['P']),altered['M']),altered['P'])
   z=[d['N']*U[i][r]for i in range(n)];r2=reconstruct(altered)
   assert not member(d,res,z) and member(altered,r2,z)
   # Independent direct Cramer coordinate witness; not trusted T.
   _,p,det,j=sat_oracle(d['P']);_,p2,det2,j2=sat_oracle(altered['P']);c+=j+j2
   assert direct_coords(d['P'],z,p,det) is None and direct_coords(altered['P'],z,p2,det2)==[0]*(r-1)+[d['N']]
   label='same abstract local chart, different primitive ambient embedding'
   witness={'scaled_integer':z,'member_original':False,'member_altered':True}
  else:
   # Same embedded arithmetic lattice, but different physical metric.
   altered['M']=scalar(d['M'],2);altered['claimed_gram']=scalar(d['claimed_gram'],2);r2=reconstruct(altered)
   assert r2['ambient_numerator_basis']==res['ambient_numerator_basis']
   assert Fraction(r2['squared_covolume'])==2**r*Fraction(res['squared_covolume'])
   z=[res['ambient_numerator_basis'][i][0]for i in range(n)]
   l1=Fraction(sum(x*y for x,y in zip(z,mv(d['M'],z))),d['D']**2)
   l2=Fraction(sum(x*y for x,y in zip(z,mv(altered['M'],z))),d['D']**2);assert l2==2*l1 and l1>0
   # independent weighted-minor check for altered metric.
   v,j=gram_oracle(res['ambient_numerator_basis'],F,[2*x for x in w],d['D']);c+=j;assert str(v)==r2['squared_covolume']
   label='same embedded rational lattice, different positive metric'
   witness={'scaled_integer':z,'squared_length_original':str(l1),'squared_length_altered':str(l2)}
  return {'id':id,'input':{'original':d,'altered':altered,'witness':witness},'status':'counterexample','reason':label,'original_certificate':res,'altered_certificate':r2,'oracle_checks':c}
 res=reconstruct(d);c,yes,no,off,probe=verify(d,res,F,w,rng,source)
 cov=covariance(d,res,rng)
 return {'id':id,'input':{'atlas':d,'source_basis':source,'metric_factor':F,'metric_weights':w,'probes':probe},'status':'pass','certificate':res,'oracle_checks':c,'member_probes':yes,'nonmember_probes':no,'off_subspace_probes':off,'covariance':cov}
def main(lo=48000,hi=64000):
 t=time.monotonic();rows=[]
 for i in range(lo,hi):
  try:z=case(i)
  except Exception as e:z={'id':i,'input':{'seed':384009+i},'status':'failed','error':repr(e)}
  rows.append(z)
  if len(rows)%500==0:print(i,{k:sum(z['status']==k for z in rows)for k in ('pass','refused','counterexample','failed')},time.monotonic()-t,flush=True)
 f=PTH/f'cases-{lo}-{hi}.json';f.write_text(json.dumps(rows,separators=(',',':')))
 out={'ids':[lo,hi-1],'cases':len(rows),'statuses':{k:sum(z['status']==k for z in rows)for k in ('pass','refused','counterexample','failed')},'unique_inputs':len({json.dumps(z['input'],sort_keys=True)for z in rows}),'oracle_checks':sum(z.get('oracle_checks',0)for z in rows),'member_probes':sum(z.get('member_probes',0)for z in rows),'nonmember_probes':sum(z.get('nonmember_probes',0)for z in rows),'off_subspace_probes':sum(z.get('off_subspace_probes',0)for z in rows),'seconds':time.monotonic()-t}
 print(out,flush=True)
if __name__=='__main__':main(*map(int,sys.argv[1:]))
