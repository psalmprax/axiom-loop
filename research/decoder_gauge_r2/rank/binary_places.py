from pathlib import Path
import itertools,json
from portfolio import *
P=Path(__file__).parent
# Finite binary projective residues at all places degree<=4 and one degree5.
def rem(x,p):
 while x.bit_length()>=p.bit_length():x^=p<<(x.bit_length()-p.bit_length())
 return x
def irreducibles(d):
 return [x for x in range(1<<d,1<<(d+1))if all(rem(x,y)for k in range(1,d//2+1)for y in irreducibles(k))]
mods=[None]+[x for d in range(1,5)for x in irreducibles(d)]
assert [1 if p is None else p.bit_length()-1 for p in mods]==[1,1,1,2,3,3,4,4,4]
def local_rank_cost(d):
 # exact symmetric ranks for each output subspace of dimension <=4 over F2.
 if d==5:return [0,5,8,10,11,12] # deliberately optimistic Griesmer lower bounds, not actual costs
 q=1<<d;mod=irreducibles(d)[0]
 C=[(i,j)for i in range(d)for j in range(i,d)]
 M=[sum(((a>>i&1)*(a>>j&1))<<n for n,(i,j)in enumerate(C))for a in range(1,q)]
 T=[sum(((a&mul(1<<i,1<<j,mod)).bit_count()&1)<<n for n,(i,j)in enumerate(C))for a in range(q)]
 def span(v):
  S={0}
  for x in v:S|={x^y for y in S}
  return S
 found={}
 for r in range(q):
  for sel in itertools.combinations(M,r):
   S=span(sel);z=frozenset(a for a in range(q)if T[a]in S);found[z]=min(found.get(z,r),r)
  if len(found)>0 and frozenset(range(q))in found:break
 vals=[[]for i in range(d+1)]
 for A,r in found.items():vals[len(A).bit_length()-1].append(r)
 # Need min rank for arbitrary output subspace, even if it is only subset of larger space.
 # enumerate all subspaces exactly and obtain min over supersets.
 out=[]
 for k in range(d+1):
  UU={frozenset(span(s))for s in itertools.combinations(range(1,q),k)if len(span(s))==1<<k}
  costs=[min(r for V,r in found.items()if U<=V)for U in UU];out.append(min(costs));print('local',d,k,'subspaces',len(UU),'range',min(costs),max(costs))
 return out

def instances():
 dims=[1 if p is None else p.bit_length()-1 for p in mods];D=sum(dims);assert D==23
 cols=[]
 def evalpack(poly,ps):
  out=0;off=0
  for m in ps:
   if m is None:d=1;v=(poly>>22)&1
   else:d=m.bit_length()-1;v=rem(poly,m)
   out|=v<<off;off+=d
  return out
 cols=[evalpack(1<<i,mods)for i in range(23)];iv=inverse(cols);assert iv
 # output baseline and extra evaluation linear maps on packed residue coordinates
 for extra in irreducibles(5):
  constraints=[];off=0
  for j,d in enumerate(dims+[5]):
   for x in range(1,1<<d):
    if j<9:
     hh=lin(iv,x<<off);tag=rem(hh,extra);v=rem(hh,0x1053)
    else:tag=x;v=0
    constraints.append((tag,v,j,x))
   off+=d
  assert len(constraints)==96 and all(a for a,b,j,x in constraints)
  yield dict(extra=extra,constraints=constraints,dims=dims+[5],iv=iv)
if __name__=='__main__':
 costs=[local_rank_cost(d)for d in range(1,6)];print(costs)
 rows=list(instances());(P/'binary-place-instances.json').write_text(json.dumps(rows))
 with (P/'binary-place-input.txt').open('w')as f:
  for z in rows:
   f.write(f'{z["extra"]} {len(z["constraints"])}\n');f.write(' '.join(str(d)for d in z['dims'])+'\n');f.write(' '.join(str(x)for c in costs for x in c)+'\n');f.write(''.join(f'{a} {b} {j} {x}\n'for a,b,j,x in z['constraints']))
