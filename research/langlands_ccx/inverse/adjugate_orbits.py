"""Independent exact GF64 cubic adjugate chart quotient and Galois orbit reduction."""
from itertools import combinations
from collections import defaultdict
import json,sys
MASK=(1<<64)-1

def mul(a,b,poly=67):
 z=0
 while b:
  if b&1:z^=a
  b>>=1;a<<=1
  if a&64:a^=poly
 return z

def powf(a,k):
 z=1
 while k:
  if k&1:z=mul(z,a)
  a=mul(a,a);k>>=1
 return z

def table(f):return sum(f(x)<<x for x in range(64))
class Basis:
 def __init__(self,vs=()):
  self.b={}
  for v in vs:self.add(v)
 def reduce(self,v):
  for k,b in sorted(self.b.items(),reverse=True):
   if v>>k&1:v^=b
  return v
 def add(self,v):
  v=self.reduce(v)
  if not v:return False
  k=v.bit_length()-1
  self.b[k]=v
  for l,a in list(self.b.items()):
   if l!=k and a>>k&1:self.b[l]^=v
  return True
 def __len__(self):return len(self.b)
 def key(self):return tuple(self.b[k] for k in sorted(self.b))
def combine(v,i):
 r=0
 for j,x in enumerate(v):
  if i>>j&1:r^=x
 return r
X=[MASK]+[table(lambda x,j=j:x>>j&1)for j in range(6)]
base=Basis(X);Y=[base.reduce(table(lambda x,j=j:powf(x,20)>>j&1))for j in range(6)]
W=Basis(Y);beta=next(x for x in range(2,64)if mul(x,x)^x^1==0)
N=[table(lambda x,j=j:(0,1,beta,beta^1).index(powf(x,21))>>j&1)for j in range(2)]
forms={}
for a,b in combinations(range(1,64),2):
 z=base.reduce(combine(X[1:],a)&combine(X[1:],b));forms.setdefault(z,(a,b))
cos=defaultdict(list)
for v in forms:cos[W.reduce(v)].append(v)
print('decomposables',len(forms),'quotient cosets',len(cos),'inside',len(cos[0]),flush=True)
assert not cos[0]
charts={}
for r,s in combinations(cos,2):
 if not r or not s:continue
 t=r^s
 if t in cos and t<max(r,s):continue
 B=Basis();sel=[]
 for q in cos[r]+cos[s]+cos.get(t,[]):
  if B.add(q):sel.append(q)
 if len(B)==8 and all(not B.reduce(v)for v in Y):charts[B.key()]=sel
print('charts',len(charts),flush=True)
# Transformation x -> c*x^(2^k), k=0..5,c nonzero. Its action preserves
# span of affine functions, six adjugate coordinates, and two norm coordinates.
transforms=[(c,k,tuple(mul(c,powf(x,1<<k))for x in range(64)))for c in range(1,64)for k in range(6)]
def act(v,P):return sum(((v>>p)&1)<<i for i,p in enumerate(P))
# precompute action on target-quotient complement basis for fast orbit images.
# Since chart contains W, chart's 2D excess support in quotient transforms suffice.
quotbasis=Basis(W.key()); reps=[]
for v in forms:
 z=W.reduce(v)
 if quotbasis.add(z):reps.append(z)
assert len(reps)==9
# map each quotient mask to coordinate by enumerating the small 2^9 space
qcoords={combine(reps,i):i for i in range(1<<9)}
assert len(qcoords)==512
chartq={}
for key in charts:
 b=Basis(W.reduce(v)for v in key);ck=b.key();assert len(ck)==2
 chartq[tuple(sorted(qcoords[v]for v in [ck[0],ck[1],ck[0]^ck[1]]))]=key
assert len(chartq)==len(charts)
allq=set(chartq)
# Independent complete plane census uses every nonzero quotient vector, including
# empty atom cosets; every unordered 2D projective line appears exactly once.
qcos={qcoords[q]:values for q,values in cos.items() if q!=0}
independent=set();all_planes=0
for u,v in combinations(range(1,512),2):
 w=u^v
 if w<v:continue
 all_planes+=1
 S=Basis(qcos.get(u,[])+qcos.get(v,[])+qcos.get(w,[]))
 if len(S)==8 and all(not S.reduce(t)for t in Y):independent.add((u,v,w))
assert all_planes==43435 and independent==allq
assert not any(len(Basis(v))==7 and all(not Basis(v).reduce(t)for t in Y) for v in qcos.values())
print('independent all planes',all_planes,'admitted',len(independent),flush=True)
# precompute nine-dimensional action and verify preserves adj and norm coordinate spans.
for c,k,P in transforms:
 assert all(not W.reduce(base.reduce(act(v,P)))for v in W.key())
 BN=Basis([*X,*N]);assert all(not BN.reduce(act(v,P))for v in N)
lin=[(c,k,tuple(qcoords[W.reduce(base.reduce(act(v,P)))]for v in reps))for c,k,P in transforms]
covered=[];uncovered=set(allq)
while uncovered:
 r=min(uncovered);orbit={};
 for c,k,L in lin:
  q=tuple(sorted(combine(L,v)for v in r))
  assert q in allq
  orbit.setdefault(q,(c,k))
 assert r in orbit and set(orbit)<=uncovered
 uncovered-=set(orbit)
 idx=len(covered);key=chartq[r];basis=charts[key]
 covered.append({'id':idx,'quotient':r,'gates':[forms[x]for x in basis],'basis_truths':[f'{x:016x}'for x in [*X,*basis]],'orbit_size':len(orbit),'transport':[{'quotient':q,'c':v[0],'k':v[1]}for q,v in sorted(orbit.items())]})
 print('orbit',idx,len(orbit),flush=True)
assert sum(c['orbit_size']for c in covered)==len(charts)
out={'field_modulus':67,'norm_exponent':21,'adjugate_exponent':20,'transform_size':len(lin),'chart_count':len(charts),'independent_all_planes':all_planes,'orbit_count':len(covered),'orbits':covered,'norm_tables':[f'{v:016x}'for v in N]}
json.dump(out,open(sys.argv[1],'w'),indent=2)
with open(sys.argv[2],'w')as f:
 f.write(str(len(covered))+'\n')
 for c in covered:f.write(' '.join([str(c['id']),str(c['orbit_size']),*c['basis_truths'],*out['norm_tables']])+'\n')
