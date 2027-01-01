from itertools import combinations
import json,sys
from collections import defaultdict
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
  if v:self.b[v.bit_length()-1]=v;return True
  return False
 def __len__(self):return len(self.b)
def combine(v,i):
 r=0
 for j,x in enumerate(v):
  if i>>j&1:r^=x
 return r
beta=next(x for x in range(2,64)if mul(x,x)^x^1==0)
# Inversion x^-1 = x^20 * (x^21)^2, n^2 is Frobenius over GF4.
adj=[table(lambda x,j=j:powf(x,20)>>j&1)for j in range(6)]
scalar=[table(lambda x,j=j:((0,1,beta,beta^1).index(powf(x,42)))>>j&1)for j in range(2)]
base=Basis([MASK,*adj,*scalar]);target=Basis([base.reduce(table(lambda x,j=j:powf(x,62)>>j&1))for j in range(6)])
print('dims',len(base),len(target),flush=True)
# All affine-factor products collapse to homogeneous parity products modulo base.
forms=adj+scalar
atoms={}
for a,b in combinations(range(1,1<<len(forms)),2):
 z=base.reduce(combine(forms,a)&combine(forms,b))
 if z:atoms.setdefault(z,(a,b))
cos=defaultdict(list)
for v in atoms:cos[target.reduce(v)].append(v)
inside=cos.pop(0,[]);print('atoms',len(atoms),'cosets',len(cos),'inside',len(inside),'inside rank',len(Basis(inside)),flush=True)
rank7=[]
for r,vs in cos.items():
 b=Basis(inside+vs)
 if all(not b.reduce(t)for t in target.b.values()):rank7.append(r)
print('rank7',rank7,flush=True)
# target dimension <=8 means at most two quotient directions; complete scan of all coset pairs.
# Group by maximum possible intersection rank; use sparse count bounds to prune.
# Product span containing W requires |S|>=dim(W)+dim(quot).
large=[r for r,v in cos.items() if len(v)>=2]
print('large',len(large),'size histogram',dict((k,sum(len(v)==k for v in cos.values()))for k in sorted(set(map(len,cos.values())))),flush=True)
res=[]; tested=0; total=0
for r,s in combinations(cos,2):
 t=r^s
 if t in cos and t<max(r,s):continue
 total+=1
 vs=inside+cos[r]+cos[s]+cos.get(t,[])
 if len(vs)<len(target)+2:continue
 tested+=1
 b=Basis(vs)
 if all(not b.reduce(v)for v in target.b.values()):res.append((r,s));print('found',r,s,len(b),flush=True);break
print('planes',total,'tested',tested,'admitted',res,flush=True)
json.dump({'base_rank':len(base),'target_rank':len(target),'atom_count':len(atoms),'coset_count':len(cos),'inside_rank':len(Basis(inside)),'rank7_admitted':rank7,'rank8_planes':total,'rank8_tested':tested,'rank8_admitted':res},open(sys.argv[1],'w'),indent=2)
