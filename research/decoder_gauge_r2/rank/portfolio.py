import json,itertools,random,sys
from pathlib import Path
P=Path(__file__).parent
p=0x1053
def mul(a,b,mod=p):
 c=0;n=1<<(mod.bit_length()-1)
 while b:
  if b&1:c^=a
  b>>=1;a<<=1
  if a&n:a^=mod
 return c
def powr(a,e,mod=p):
 z=1
 while e:
  if e&1:z=mul(z,a,mod)
  e>>=1;a=mul(a,a,mod)
 return z
def lin(cols,x):
 z=0
 for j,c in enumerate(cols):
  if x>>j&1:z^=c
 return z
def inverse(cols):
 B={}
 for i,v in enumerate(cols):
  t=1<<i
  while v:
   j=v.bit_length()-1
   if j in B:a,b=B[j];v^=a;t^=b
   else:B[j]=(v,t);break
  if not v:return None
 res=[]
 for i in range(len(cols)):
  v=1<<i;t=0
  while v:j=v.bit_length()-1;a,b=B[j];v^=a;t^=b
  res.append(t)
 return res
def gf8_terms():
 def residues(c):
  x=tuple(c>>i&1 for i in range(5));return x[0]|x[4]<<1|((sum(x)&1)<<2)|((x[0]^x[2]^x[3])<<3)|((x[1]^x[2]^x[4])<<4)
 rev={residues(c):c for c in range(32)};out=[]
 for r,s in zip((1,4,7,5,6,3),(1,2,4,24,8,16)):
  x=rev[s]
  while x.bit_length()>3:x^=11<<(x.bit_length()-4)
  out.append((r,r,x))
 return out
def matrixinv(M,mod=11):
 n=len(M);M=[list(x)+[int(i==j)for j in range(n)]for i,x in enumerate(M)];q=1<<(mod.bit_length()-1)
 for i in range(n):
  j=next(j for j in range(i,n)if M[j][i]);M[i],M[j]=M[j],M[i];v=powr(M[i][i],q-2,mod);M[i]=[mul(v,x,mod)for x in M[i]]
  for j in range(n):
   if j!=i:
    v=M[j][i];M[j]=[a^mul(v,b,mod)for a,b in zip(M[j],M[i])]
 return [x[n:]for x in M]
def xor(xs):
 z=0
 for x in xs:z^=x
 return z
def verify(terms):
 for i in range(12):
  for j in range(12):
   z=xor(c for a,b,c in terms if a>>i&1 and b>>j&1)
   assert z==mul(1<<i,1<<j)
 return terms
def gf8_candidates(n=500):
 root=next(a for a in range(2,4096)if powr(a,3)^a^1==0);emb=[1,root,mul(root,root)];points=list(itertools.combinations(range(9),7));interps={pts:matrixinv([[int(i==6)if a==8 else powr(a,i,11)for i in range(7)]for a in pts])for pts in points}
 rng=random.Random(31072345);ws=list(range(2,4096));rng.shuffle(ws);seen=0
 for w in ws:
  cols=[mul(c,powr(w,i))for i in range(4)for c in emb];iv=inverse(cols)
  if iv is None:continue
  pts=points[:];rng.shuffle(pts)
  for pt in pts[:4]:
   I=interps[pt];terms=[]
   for j,a in enumerate(pt):
    L=xor(mul(lin(emb,I[i][j]),powr(w,i))for i in range(7));ev=[c>>9 if a==8 else xor(mul(c>>(3*i)&7,powr(a,i,11),11)for i in range(4))for c in iv]
    for l,r,o in gf8_terms():
     lm=sum(((l&v).bit_count()&1)<<i for i,v in enumerate(ev));rm=sum(((r&v).bit_count()&1)<<i for i,v in enumerate(ev));terms.append((lm,rm,mul(L,lin(emb,o))))
   yield verify(terms);seen+=1
   if seen>=n:return

def actual_seeds():
 r=json.loads((P/'rank-r6-fixture.json').read_text())
 for x in r['rows']:
  p=x['payload'];iv=inverse(p['field']['left_to_poly']);jv=inverse(p['field']['right_to_poly']);kv=inverse(p['field']['poly_to_out']);mask=lambda a,col:sum(((a&v).bit_count()&1)<<i for i,v in enumerate(col));terms=[(mask(a,iv),mask(b,jv),lin(kv,c))for a,b,c in p['terms']];yield verify(terms)
if __name__=='__main__':
 seeds=list(actual_seeds())+list(gf8_candidates(800));print(len(seeds),sum(all(a==b for a,b,c in s)for s in seeds));f=P/'seeds.txt';f.write_text(''.join(f'{len(s)}\n'+''.join(f'{a} {b} {c}\n'for a,b,c in s)for s in seeds))
