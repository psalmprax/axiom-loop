from pathlib import Path
import itertools,json,sys
from portfolio import *
P=Path(__file__).parent
Q=8
root=next(a for a in range(2,4096)if powr(a,3)^a^1==0);emb=[1,root,mul(root,root)]
pts=tuple(range(7));I=matrixinv([[powr(a,i,11)for i in range(7)]for a in pts]);extra=[7,8]
lam=[[xor(mul(int(i==6)if a==8 else powr(a,i,11),I[i][j],11)for i in range(7))for j in range(7)]for a in extra]
def instances():
 # distinct generators by projective minimal-polynomial class, verify every one.
 seen=set()
 for w in range(2,4096):
  cols=[mul(c,powr(w,i))for i in range(4)for c in emb];iv=inverse(cols)
  if iv is None:continue
  # Normalized generator under GF8 Frobenius conjugacy (same cost).
  orb={powr(w,8**k)for k in range(4)};rep=min(orb)
  if rep in seen:continue
  seen.add(rep);L=[xor(mul(lin(emb,I[i][j]),powr(w,i))for i in range(7))for j in range(7)]
  constraints=[];labels={}
  for j in range(9):
   for x in range(1,8):
    z=(mul(lam[0][j],x,11)|(mul(lam[1][j],x,11)<<3))if j<7 else x<<(3*(j-7));v=mul(L[j],lin(emb,x))if j<7 else 0
    assert z not in labels;labels[z]=(v,j,x);constraints.append((z,v,j))
  assert len(labels)==63 and set(labels)==set(range(1,64))
  yield dict(w=w,L=L,constraints=sorted(constraints),iv=iv)
def make_terms(z,values):
 assert len(values)==64 and values[0]==0
 L=z['L'];iv=z['iv'];terms=[];stats=[]
 for j,a in enumerate(tuple(range(9))):
  maps=[]
  for x in [1,2,4]:
   tag=(mul(lam[0][j],x,11)|(mul(lam[1][j],x,11)<<3))if j<7 else x<<(3*(j-7));maps.append((mul(L[j],lin(emb,x))if j<7 else 0)^values[tag])
  ev=[c>>9 if a==8 else xor(mul(c>>(3*i)&7,powr(a,i,11),11)for i in range(4))for c in iv]
  # Seven possible nonzero binary input masks, square matrices in 3D.
  def mm(v):return sum(((v>>i&1)*(v>>k&1))<<n for n,(i,k)in enumerate((i,k)for i in range(3)for k in range(i,3)))
  def solve(B,x):
   t=0
   while x:
    j=x.bit_length()-1
    if j not in B:return None
    u,k=B[j];x^=u;t^=k
   return t
  target=[sum((lin(maps,mul(1<<i,1<<k,11))>>b&1)<<n for n,(i,k)in enumerate((i,k)for i in range(3)for k in range(i,3)))for b in range(12)]
  best=None
  for r in range(7):
   for sel in itertools.combinations(range(1,8),r):
    B={}
    for i,c in enumerate(sel):
     x=mm(c);t=1<<i
     while x:
      k=x.bit_length()-1
      if k in B:v,u=B[k];x^=v;t^=u
      else:B[k]=(x,t);break
    co=[solve(B,x)for x in target]
    if None in co:continue
    bterms=[]
    for i,c in enumerate(sel):
     v=sum((t>>i&1)<<k for k,t in enumerate(co));lm=sum(((c&x).bit_count()&1)<<b for b,x in enumerate(ev));assert v;bterms.append((lm,lm,v))
    best=bterms;break
   if best is not None:break
  assert best is not None;terms+=best;stats.append((j,len(best),len(set(lin(maps,x)for x in range(8)))))
 return verify(terms),stats
if __name__=='__main__':
 allrows=list(instances());print('generators',len(allrows));(P/'place-instances.json').write_text(json.dumps(allrows,separators=(',',':')))
 # native input sample for all constraint bases
 with (P/'place-input.txt').open('w')as f:
  for z in allrows:
   f.write(str(z['w'])+'\n');f.write(''.join(f'{a} {b} {j}\n'for a,b,j in z['constraints']))
 v=[0]*64;t,stats=make_terms(allrows[0],v);print(len(t),stats)
