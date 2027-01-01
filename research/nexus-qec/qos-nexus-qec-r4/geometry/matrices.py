"""Actual binary BCH source matrices and exact quantum two-coordinate puncturing."""
from pathlib import Path
import sys,json,hashlib
P=Path(__file__).parent;R=P.parents[1];PRIOR=R/'qos-nexus-qec/rate-bound'
sys.path.insert(0,str(PRIOR))
from bch_codes import gf_mul,row_basis,null_basis,insert,inverse,dot,in_span
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def primitive(m):
 n=2**m-1
 for poly in range(2**m+1,2**(m+1),2):
  x=1;seen=[]
  for _ in range(n):
   if x==0 or x in seen:break
   seen.append(x);x=gf_mul(x,2,m,poly)
  if len(seen)==n and x==1:return poly,seen
 raise ValueError('no primitive polynomial')
def source(m,t,design):
 n=2**m-1;poly,alpha=primitive(m);assert len(set(alpha))==n
 raw=[]
 for e in range(1,2*t,2):
  vals=[alpha[e*j%n]for j in range(n)]
  for b in range(m):raw.append(sum(1<<j for j,v in enumerate(vals)if v>>b&1))
 H=list(row_basis(raw).values());r=len(H);k=n-2*r
 roots=set()
 for e in range(1,2*t,2):
  q=e
  for _ in range(m):roots.add(q);q=2*q%n
 assert sorted(roots)==design['roots'] and len(roots)==r==design['r'] and k==design['k']
 assert not roots.intersection({(-x)%n for x in roots}) and all(not dot(x,y)for x in H for y in H)
 assert all(in_span(H,h)for h in raw)
 assert set(range(1,2*t+1))<=roots
 return dict(name=design['name'],n=n,k=k,r=r,m=m,t=t,distance_lower=2*t+1,primitive_polynomial=poly,alpha_powers=alpha,H=H,raw_root_rows=raw,root_exponents=sorted(roots),actual_orthogonality_checks=r*r,actual_root_rows=len(raw),actual_primitive_elements=n)
def pair(H,n):
 r=len(H);k=n-2*r
 b=row_basis(H);X=[]
 for v in null_basis(H,n):
  if insert(b,v):X.append(v)
 assert len(X)==k
 gram=[sum(dot(a,b)<<j for j,b in enumerate(X))for a in X];inv=inverse(gram,k)
 Z=[]
 for row in inv:
  z=0
  while row:
   j=(row&-row).bit_length()-1;row^=1<<j;z^=X[j]
  Z.append(z)
 assert all(not dot(h,x)for h in H for x in X+Z)
 assert all(dot(x,z)==(i==j)for i,x in enumerate(X)for j,z in enumerate(Z))
 return X,Z
def puncture_two(parent):
 H=parent['H'];rows=H.copy();n=parent['n'];i=0
 for col in (0,1):
  p=next(j for j in range(i,len(rows))if rows[j]>>col&1);rows[i],rows[p]=rows[p],rows[i]
  for j in range(len(rows)):
   if j!=i and rows[j]>>col&1:rows[j]^=rows[i]
  i+=1
 shortened=rows[2:];assert all(not h&3 and in_span(H,h)for h in shortened)
 assert len(row_basis(shortened))==parent['r']-2 and len(row_basis(rows))==parent['r']
 Hp=[h>>2 for h in shortened];nn=n-2;rr=len(Hp);kk=nn-2*rr
 assert kk==parent['k']+2 and all(not dot(x,y)for x in Hp for y in Hp)
 # Punctured C subset kernel Hp by row shortening; C puncturing injective
 # because BCH d>=61 >2. Both dimensions equal parent n-r.
 assert nn-rr==n-parent['r']
 return dict(name=parent['name']+'p2',n=nn,k=kk,r=rr,t=parent['t']-1,distance_lower=parent['distance_lower']-2,H=Hp,punctures=[0,1],restriction_rank=2,shortened_parent_rows=shortened,dimension_punctured_kernel=nn-rr,dimension_original_kernel=n-parent['r'],parent=parent['name'])
def run():
 codes=json.loads((P/'codes.json').read_text())['base'];selected=json.loads((P/'search.json').read_text())['selected'];assert selected['sequence']==['B127t6','B2047t30p2']
 a=source(7,6,next(x for x in codes if x['name']=='B127t6'))
 b=source(11,30,next(x for x in codes if x['name']=='B2047t30'));c=puncture_two(b)
 for z in (a,c):
  x,y=pair(z['H'],z['n']);z['logical_X']=x;z['logical_Z']=y;z['actual_logical_pair_checks']=len(x)*len(y);z['actual_logical_check_pairs']=2*len(x)*len(z['H'])
 out=dict(passed=True,source_prior_arithmetic_sha256=sha(PRIOR/'bch_codes.py'),base=a,parent=b,punctured=c,scope='Actual exact field primitive cycles, root check span, GF2 ranks, H self-orthogonality, logical pair bases. Consecutive BCH roots imply no nonzero kernel word weight≤2t by Vandermonde; puncture two independent columns after shortening row checks preserves CSS, kernel exactly punctured parent C by dimension and injectivity; d lower≥dparent−2. No exhaustive enumeration of all large correctable patterns.')
 (P/'matrices.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');print([(z['name'],z['n'],z['k'],z['r'],z['distance_lower'])for z in (a,b,c)])
 return out
if __name__=='__main__':run()
