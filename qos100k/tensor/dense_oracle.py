"""Independent exact dense oracle over Z[zeta8]/(zeta8^4+1) with powers-of-two denominator.
No MPS primitives or ring implementation imported. Small n only.
"""
from __future__ import annotations
import random,hashlib
Z=(0,0,0,0);I=(1,0,0,0)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def prod(a,b):
 c=[0]*4
 for i,x in enumerate(a):
  for j,y in enumerate(b):c[(i+j)%4]+=(-1 if i+j>=4 else 1)*x*y
 return tuple(c)
def phase(a,k):
 v=[0]*4;v[k%4]=(-1)**((k%8)//4);return prod(a,v)
def star(a):return a[0],-a[3],-a[2],-a[1]
def norm(a):
 z=prod(a,star(a));assert z[2]==0 and z[1]==-z[3];return z[0],z[1]
def order(a,b):
 # Sign of a + b sqrt(2), independently using integer sqrt bound.
 if a>=0 and b>=0:return int(a!=0 or b!=0)
 if a<=0 and b<=0:return -int(a!=0 or b!=0)
 return (1 if a>0 else -1)if a*a>2*b*b else (1 if b>0 else -1)
def rand(w0,w1,rng):
 a,b=w0;c,d=w0[0]+w1[0],w0[1]+w1[1]
 if order(a,b)==0:return 1
 if order(w1[0],w1[1])==0:return 0
 prefix=0
 for k in range(1,4097):
  prefix=prefix*2+rng.getrandbits(1);m=1<<k
  if order(m*a-(prefix+1)*c,m*b-(prefix+1)*d)>=0:return 0
  if order(m*a-prefix*c,m*b-prefix*d)<=0:return 1
 raise RuntimeError('dense random interval cap')

def execute(n,gates):
 assert n<=12;v=[Z]*(1<<n);v[0]=I;e=0
 for op,*qs in gates:
  q=qs[0];mask=1<<q
  if op=='H':
   for i in range(len(v)):
    if i&mask:continue
    j=i|mask;x,y=v[i],v[j];v[i]=prod(add(x,y),(0,1,0,-1));v[j]=prod(minus(x,y),(0,1,0,-1))
   e+=1;continue
  if op in ('Z','S','SDG','T','TDG'):
   k={'Z':4,'S':2,'SDG':6,'T':1,'TDG':7}[op]
   v=[phase(a,k)if i&mask else a for i,a in enumerate(v)];continue
  if op=='Y':
   out=[Z]*len(v)
   for i,a in enumerate(v):out[i^mask]=phase(a,6 if i&mask else 2)
   v=out;continue
  if op in ('CZ','CCZ'):
   m=sum(1<<j for j in qs);v=[phase(a,4)if i&m==m else a for i,a in enumerate(v)];continue
  out=[Z]*len(v)
  for i,a in enumerate(v):
   if op=='X':j=i^mask
   elif op=='CX':j=i^(1<<qs[1])if i&mask else i
   elif op=='CCX':j=i^(1<<qs[2])if i&mask and i&(1<<qs[1]) else i
   elif op=='SWAP':j=i^((1<<q)|(1<<qs[1]))if bool(i&mask)!=bool(i&(1<<qs[1]))else i
   else:raise ValueError(op)
   out[j]=a
  v=out
 return v,e

def convert(z,e):
 a,b,c,d=z;z=(2*a,b-d,2*c,b+d);e+=1
 if not any(z):return (Z,0)
 while e and all(t%2==0 for t in z):z=tuple(t//2 for t in z);e-=1
 return z,e

def sample(n,v,shots,seed,measure):
 w=[norm(x)for x in v];r=random.Random(seed);out=[]
 for _ in range(shots):
  candidates=list(range(1<<n));bts=[]
  for q in range(n):
   p=[[],[]];ww=[[0,0],[0,0]]
   for i in candidates:
    b=i>>q&1;p[b].append(i);a,c=w[i];ww[b][0]+=a;ww[b][1]+=c
   b=rand(*ww,r);candidates=p[b];bts.append(b)
  out.append(bytes(bts[q]for q in measure))
 return out
