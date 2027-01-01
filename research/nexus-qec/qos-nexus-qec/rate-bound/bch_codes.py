"""Exact binary primitive narrow-sense BCH CSS construction and logical bases."""
from pathlib import Path
import json,hashlib
D=Path(__file__).parent
PRIMITIVE={3:0b1011,5:0b100101,6:0b1000011,7:0b10000011}
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def gf_mul(a,b,m,poly):
 r=0
 while b:
  if b&1:r^=a
  b>>=1;a<<=1
  if a>>m:a^=poly
 return r
def gf_pow(a,n,m,poly):
 z=1
 while n:
  if n&1:z=gf_mul(z,a,m,poly)
  a=gf_mul(a,a,m,poly);n>>=1
 return z
def row_basis(rows):
 b={}
 for v in rows:
  while v:
   p=v.bit_length()-1
   if p not in b:b[p]=v;break
   v^=b[p]
 return b
def insert(b,v):
 while v:
  p=v.bit_length()-1
  if p not in b:b[p]=v;return True
  v^=b[p]
 return False
def in_span(rows,v):
 b=row_basis(rows)
 while v:
  p=v.bit_length()-1
  if p not in b:return False
  v^=b[p]
 return True
def dot(x,y):return (x&y).bit_count()&1
def null_basis(rows,n):
 a=list(rows);pivot=[];i=0
 for j in range(n):
  k=next((k for k in range(i,len(a))if a[k]>>j&1),None)
  if k is None:continue
  a[i],a[k]=a[k],a[i]
  for k in range(len(a)):
   if k!=i and a[k]>>j&1:a[k]^=a[i]
  pivot.append(j);i+=1
  if i==len(a):break
 pset=set(pivot);out=[]
 for j in range(n):
  if j in pset:continue
  v=1<<j
  for k,p in enumerate(pivot):
   if a[k]>>j&1:v|=1<<p
  assert all(not dot(v,r)for r in rows);out.append(v)
 return out
def inverse(rows,n):
 a=list(rows);b=[1<<i for i in range(n)]
 for j in range(n):
  k=next((k for k in range(j,n)if a[k]>>j&1),None)
  assert k is not None;a[j],a[k]=a[k],a[j];b[j],b[k]=b[k],b[j]
  for k in range(n):
   if k!=j and a[k]>>j&1:a[k]^=a[j];b[k]^=b[j]
 assert a==[1<<i for i in range(n)]
 return b

def code(m,t):
 n=(1<<m)-1;poly=PRIMITIVE[m];alpha=[gf_pow(2,j,m,poly)for j in range(n)]
 assert len(set(alpha))==n and set(alpha)==set(range(1,n+1))and gf_pow(2,n,m,poly)==1
 # Additional independently checked field inverses, and primitive powers.
 assert all(gf_mul(x,gf_pow(x,n-1,m,poly),m,poly)==1 for x in alpha)
 raw=[]
 for e in range(1,2*t,2):
  vals=[alpha[e*j%n]for j in range(n)]
  for b in range(m):raw.append(sum(1<<j for j,x in enumerate(vals)if x>>b&1))
 H=list(row_basis(raw).values());r=len(H);k=n-2*r;assert k>0 and all(not dot(a,b)for a in H for b in H)
 K=null_basis(H,n);assert len(K)==n-r
 # Complement to stabilizer subspace; paired logical bases for X and Z.
 span=row_basis(H);X=[]
 for v in K:
  if insert(span,v):X.append(v)
 assert len(X)==k
 gram=[sum(dot(a,b)<<j for j,b in enumerate(X))for a in X];inv=inverse(gram,k)
 Z=[]
 for row in inv:
  z=0
  for j,x in enumerate(X):
   if row>>j&1:z^=x
  Z.append(z)
 assert all(dot(x,z)==(i==j)for i,x in enumerate(X)for j,z in enumerate(Z))
 assert all(not dot(h,x)for h in H for x in X+Z)
 cols=[sum(((h>>j)&1)<<i for i,h in enumerate(H))for j in range(n)]
 assert all(cols)and len(set(cols))==n
 # Every raw BCH root check is in the transmitted reduced H span.
 assert all(in_span(H,h)for h in raw)
 # GF(2) parity makes even root sums Frobenius powers of odd-root sums.
 # Verify concrete exponent orbit coverage 1..2t within these odd checks.
 covered=set()
 for e in range(1,2*t,2):
  v=e
  for _ in range(m):covered.add(v);v=(2*v)%n
 assert set(range(1,2*t+1))<=covered
 return {'m':m,'t':t,'n':n,'rank_H':r,'k':k,'designed_classical_distance':2*t+1,'primitive_polynomial':poly,'alpha_powers':alpha,'H':[hex(x)for x in H],'raw_root_rows':[hex(x)for x in raw],'columns':cols,'logical_X':[hex(x)for x in X],'logical_Z':[hex(x)for x in Z],'paired_logical_commutation_verified':True,'H_self_orthogonal_verified':True,'H_row_weights':[x.bit_count()for x in H],'logical_X_weights':[x.bit_count()for x in X],'logical_Z_weights':[x.bit_count()for x in Z],'bch_root_exponents_covered':sorted(covered),'scope':'binary CSS with H_X=H_Z=H; exact GF field and CSS algebra; distance lower bound requires syndrome uniqueness or BCH Vandermonde theorem'}

if __name__=='__main__':
 out=D/'output';out.mkdir(exist_ok=True)
 for m,t in [(3,1),(5,2),(6,2),(6,3),(7,2),(7,3),(7,4)]:
  c=code(m,t);tag=f'n{c["n"]}-t{t}';(out/f'{tag}-matrix.json').write_bytes(canonical(c));(out/f'{tag}-cols.txt').write_text(f'{c["n"]} {t}\n'+' '.join(map(str,c['columns']))+'\n');print(tag,c['rank_H'],c['k'],digest(c),flush=True)
