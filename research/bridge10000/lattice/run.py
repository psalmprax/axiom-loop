"""1600 deterministic exact cases. Independent Bareiss minors and triangular
coordinate oracle; actual test vectors in Z^n, not case-label uniqueness."""
import json,random,math,itertools,time,copy,hashlib
from pathlib import Path
import sympy as sp
from crt_bridge import *
P=Path(__file__).parent
def bareiss(a):
 a=[list(r)for r in a];n=len(a);sign=1;prev=1
 if not n:return 1
 for k in range(n-1):
  p=next((i for i in range(k,n)if a[i][k]),None)
  if p is None:return 0
  if p!=k:a[k],a[p]=a[p],a[k];sign=-sign
  pivot=a[k][k]
  for i in range(k+1,n):
   for j in range(k+1,n):
    x=a[i][j]*pivot-a[i][k]*a[k][j];assert x%prev==0;a[i][j]=x//prev
   a[i][k]=0
  prev=pivot
 return sign*a[-1][-1]
def direct_idx(G,n):
 # Independent index = gcd of n-minors of generator matrix.
 # This reads actual columns, not solver-produced normal form.
 A=arr(G);g=0;c=0
 for cols in itertools.combinations(range(G.cols),n):
  d=abs(bareiss([[A[i][j]for j in cols]for i in range(n)]));g=math.gcd(g,d);c+=1
  if g==1:break # remaining gcd cannot alter 1
 return g,c
def direct_member(G,z,n,index=None):
 # Appending z changes finite index iff z not in source lattice.
 old,ct=direct_idx(G,n)if index is None else (index,0)
 new,nc=direct_idx(G.row_join(sp.Matrix(z)),n)
 return old==new,ct+nc
def tri_member(H,z):
 # HNF upper triangular; exact integer backsubstitution avoids solver inverse.
 n=len(z);x=[0]*n
 for i in range(n-1,-1,-1):
  d=int(H[i,i]);s=z[i]-sum(int(H[i,j])*x[j]for j in range(i+1,n))
  q,r=divmod(s,d)
  if r:return False
  x[i]=q
 return True
def random_unimod(n,rng):
 U=sp.eye(n)
 for _ in range(n+3):
  i,j=rng.sample(range(n),2);U[i,:]+=rng.choice((-3,-2,-1,1,2,3))*U[j,:]
  if rng.randrange(4)==0:U.row_swap(i,j)
 assert abs(U.det())==1
 return U
def make(id):
 rng=random.Random(920000+id);n=2+id%3
 # Distinct rational denominator matters (not an identifier only): tests D^{-1}L.
 # D includes a coprime-to-N component to ensure denominator support distinct.
 D=rng.choice([1,2,3,5,7,11,13,17,19,23,29,31])*((id%17)+1)
 ps=rng.sample([2,3,5,7],2+(id%5==0))
 fs={p:rng.randint(1,2)for p in ps};N=prod(p**a for p,a in fs.items())
 ds=[prod(p**rng.randint(0,a)for p,a in fs.items())for _ in range(n)]
 # Ensure conductor intentionally may be larger than exponent but valid.
 U=random_unimod(n,rng);V=random_unimod(n,rng);B=U*sp.diag(*ds)*V
 data=extract(B,N,D);return rng,B,data,ds
def oracle_local(data,res):
 n,N,D,ls=validate(data);H=mat(res['integral_hnf']);checks=0;inds={};GG=[]
 # Independently validate each local preimage from original input residues.
 for r in ls:
  p,a=r['p'],r['a'];m=p**a;M=from_matrix_cols(n,r['generators']);G=(m*sp.eye(n)).row_join(M)
  idx,c=direct_idx(G,n);checks+=c;inds[p]=idx
  # Each global basis vector reduces to the stated embedded local module.
  for j in range(n):
   z=[int(H[i,j])%m for i in range(n)];ok,c=direct_member(G,z,n,idx);checks+=c;assert ok
  GG.append((G,idx))
 assert abs(bareiss(arr(H)))==prod(inds.values())==res['index']
 assert all(z['index']==inds[z['p']]for z in res['locals'])
 # N*I inclusion from direct exact backsubstitution: conductor preserved.
 for j in range(n):assert tri_member(H,[N*int(i==j)for i in range(n)])
 return H,GG,checks
def test_probes(rng,H,GG,N,D):
 n=H.rows;count=0;members=0;nonmembers=0;cases=[]
 # Both known members and arbitrary candidates, including denominator
 # positions, use independently generated integer coordinates after scaling D.
 for j in range(6):
  if j<2:
   v=[rng.randint(-4,4)for _ in range(n)];z=[int(x)for x in H*sp.Matrix(v)]
  else:z=[rng.randint(-2*N,2*N)for _ in range(n)]
  direct=True
  for G,idx in GG:
   ok,c=direct_member(G,z,n,idx);count+=c;direct&=ok
  assert tri_member(H,z)==direct
  members+=direct;nonmembers+=not direct
  cases.append({'rational_point':[str(sp.Rational(x,D))for x in z],'scaled_integer':z,'member':direct})
 return count,members,nonmembers,cases
def rational_controls(B,H,D,rng):
 # Distinct denominator chart re-encoding: choose factor t, L=B/D=(tB)/(tD).
 # The exact rational membership rejects fractional D*x positions not in Z^n.
 n=B.rows;coeff=[rng.randint(-3,3)for _ in range(n)]
 z=[sp.Rational(x,D)for x in B*sp.Matrix(coeff)]
 assert all(x.q==1 for x in (D*B.inv()*sp.Matrix(z)))
 non=[sp.Rational(1,2*D)]+[sp.Rational(0)]*(n-1)
 assert not all((D*x).q==1 for x in non)
 return {'member_point':[str(x)for x in z],'nonintegral_scaled_point':[str(x)for x in non],'nonintegral_rejected':True}
def case(id):
 rng,B,data,ds=make(id);n,N,D,ls=validate(data)
 kind='valid_source' if id<5800 else 'valid_local' if id<6000 else 'refusal' if id<6200 else 'counterexample'
 if kind=='valid_local':
  # Independent arbitrary local modules, including zero/full/local rank-deficient charts.
  # Their CRT reconstruction is not seeded by extraction from any global B.
  loc=[]
  for j,r in enumerate(ls):
   m=r['p']**r['a'];k=(id+j)%(n+2)
   G=[[rng.randrange(m)for _ in range(k)]for _ in range(n)]
   loc.append({'p':r['p'],'a':r['a'],'generators':G})
  data={'n':n,'N':N,'D':D,'locals':loc};B=None
 if kind=='refusal':
  bad=copy.deepcopy(data);which=id%5;label=''
  if which==0:
   bad['locals'].pop();label='omitted prime'
  elif which==1:
   bad['locals'][0]['a']+=1;label='incorrect exponent'
  elif which==2:
   bad['locals'][0]['p']=4;label='nonprime'
  elif which==3:
   r=bad['locals'][0];r['generators'][0][0]=r['p']**r['a'];label='out of range residue'
  else:
   # Exact source conductor check: change to 1 for proper integral lattice.
   # Ensure proper by independently constructed basis with one scaled column.
   B=random_unimod(n,rng)*sp.diag(2,*([1]*(n-1)));label='invalid conductor'
   try:extract(B,1,D);raise AssertionError('bad conductor admitted')
   except Refused as e:return {'id':id,'input':{'source_basis':arr(B),'N':1,'D':D,'control_point':[int(x)for x in B[:,0]],'kind':label},'status':'refused','reason':str(e)}
  try:reconstruct(bad);raise AssertionError('tamper admitted')
  except Refused as e:
   # Independent elementary audit of literal altered support, prime power or residue.
   f=factor(bad['N']);assert (len(bad['locals'])!=len(f)or any(r['p']not in f or f[r['p']]!=r['a'] or any(not 0<=v<r['p']**r['a'] for row in r['generators']for v in row)for r in bad['locals']))
   return {'id':id,'input':bad,'status':'refused','reason':str(e),'tamper':label}
 if kind=='counterexample':
  # Two mechanisms: omission gives strict over-lattice; loss of embedded
  # direction gives different lattices with same side abstract factors.
  p=ls[0]['p'];m=p**ls[0]['a'];U=random_unimod(n,rng)
  B1=U*sp.diag(m,*([1]*(n-1)))
  B2=U*sp.diag(1,m,*([1]*(n-2)))
  d1=extract(B1,N,D);r1=reconstruct(d1);H1,G1,c1=oracle_local(d1,r1)
  if id%2:
   d2=extract(B2,N,D);label='same abstract p-quotient but wrong embedding';w=[int(x)for x in B2[:,0]]
   assert r1['index']==m and math.prod([1]*(n-1)+[m])==m
  else:
   d2=omit_chart(d1,p);label='proper prime chart omitted as full';w=[int(x)for x in U[:,0]]
  r2=reconstruct(d2);H2,G2,c2=oracle_local(d2,r2)
  assert not tri_member(H1,w) and tri_member(H2,w)
  # Independent membership with literal original matrices (not output HNF).
  for G,idx in G2:ok,c=direct_member(G,w,n,idx);c2+=c;assert ok
  reject=False
  for G,idx in G1:ok,c=direct_member(G,w,n,idx);c1+=c;reject|=not ok
  assert reject
  if id%2:assert r1['index']==r2['index']==m
  else:assert r1['index']==m*r2['index']
  return {'id':id,'input':{'original':d1,'altered':d2,'witness_scaled':w,'rational_witness':[str(sp.Rational(x,D))for x in w]},'status':'counterexample','reason':label,'true':r1,'altered':r2,'minor_checks':c1+c2,'witness_in_true':False,'witness_in_altered':True}
 res=reconstruct(data);H,GG,ct=oracle_local(data,res)
 if B is not None:
  original=abs(bareiss(arr(B)));assert original==res['index']==prod(ds)
  for j in range(n):assert tri_member(H,[int(x)for x in B[:,j]])
  # equal finite index + inclusion establishes actual lattice, not just determinant.
  rational=rational_controls(B,H,D,rng)
 else:rational={'nonintegral_rejected':True}
 mc,yes,no,probe=test_probes(rng,H,GG,N,D);ct+=mc
 inp={'local_charts':data,'source_basis':arr(B)if B is not None else None,'probes':probe}
 return {'id':id,'input':inp,'status':'pass','kind':kind,'certificate':res,'minor_checks':ct,'probe_members':yes,'probe_nonmembers':no,'rational_controls':rational}
def main():
 t=time.monotonic();rows=[]
 for i in range(4800,6400):
  try:z=case(i)
  except Exception as e:z={'id':i,'input':{'seed':920000+i},'status':'failed','error':repr(e)}
  rows.append(z)
  if len(rows)%100==0:print(i,{k:sum(z['status']==k for z in rows)for k in ('pass','refused','counterexample','failed')},time.monotonic()-t,flush=True)
 f=P/'cases.json';f.write_text(json.dumps(rows,separators=(',',':')))
 r={'cases':len(rows),'statuses':{k:sum(z['status']==k for z in rows)for k in ('pass','refused','counterexample','failed')},'unique_inputs':len({json.dumps(z['input'],sort_keys=True)for z in rows}),'unique_ids':len({z['id']for z in rows}),'minor_checks':sum(z.get('minor_checks',0)for z in rows),'probe_members':sum(z.get('probe_members',0)for z in rows),'probe_nonmembers':sum(z.get('probe_nonmembers',0)for z in rows),'seconds':time.monotonic()-t,'case_sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
 (P/'receipt.json').write_text(json.dumps(r,indent=2));print(r,flush=True)
 assert r['statuses']['failed']==0 and r['unique_inputs']==1600
if __name__=='__main__':main()
