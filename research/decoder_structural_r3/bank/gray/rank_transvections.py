"""Exact GF(2) factorization of GL(n) into rank(M-I) transvections.

For x not fixed by M, u=Mx+x. Choose v annihilating the fixed
space with v(x)=v(Mx)=1, hence v(u)=0. T=I+u v^T is an involution
and TM fixes the previous fixed space plus x. Rank(M-I) drops by one.
"""
def apply(cols,x):
 out=0
 for i,c in enumerate(cols):
  if x>>i&1:out^=c
 return out

def kernel(cols):
 basis={};out=[]
 for i,a in enumerate(cols):
  v=1<<i
  while a:
   k=a.bit_length()-1
   if k not in basis:basis[k]=(a,v);break
   b,u=basis[k];a^=b;v^=u
  if not a:out.append(v)
 return out

def solve(rows,n):
 piv={}
 for a,b in rows:
  while a:
   k=a.bit_length()-1
   if k not in piv:piv[k]=(a,b);break
   x,y=piv[k];a^=x;b^=y
  if not a and b:raise ValueError("inconsistent functional")
 out=0
 for k,(a,b) in sorted(piv.items()):
  if ((a&out).bit_count()&1)!=b:out|=1<<k
 assert all(((a&out).bit_count()&1)==b for a,b in rows)
 return out

def transvections(cols):
 n=len(cols);I=[1<<i for i in range(n)]
 if kernel(cols):raise ValueError("invertible matrix required")
 M=list(cols);out=[]
 while M!=I:
  fixed=kernel([a^b for a,b in zip(M,I)])
  j=next(i for i in range(n)if M[i]!=I[i]);u=M[j]^I[j]
  v=solve([(f,0)for f in fixed]+[(I[j],1),(M[j],1)],n)
  assert (u&v).bit_count()%2==0 and u and v
  M=[a^u if (a&v).bit_count()&1 else a for a in M]
  assert len(kernel([a^b for a,b in zip(M,I)]))==len(fixed)+1
  out.append((u,v))
 factors=out[::-1]
 for j in range(n):
  x=1<<j
  for u,v in factors:
   if (x&v).bit_count()&1:x^=u
  assert x==cols[j]
 assert len(factors)==n-len(kernel([a^b for a,b in zip(cols,I)]))
 return factors

def controlled_map(w,cols,ctrl):
 out=[]
 for u,v in transvections(cols):
  j=(u&-u).bit_length()-1
  fan=[f'CX q{w[j]} q{w[k]}'for k in range(len(w))if k!=j and u>>k&1]
  # fanout chart F(u)=e_j; v' = v F^-1 has zero pivot coefficient.
  vp=v&~(1<<j)
  assert vp and (u&v).bit_count()%2==0
  k=(vp&-vp).bit_length()-1
  parity=[f'CX q{w[l]} q{w[k]}'for l in range(len(w))if l!=k and vp>>l&1]
  out+=fan+parity+[f'CCX q{ctrl} q{w[k]} q{w[j]}']+parity[::-1]+fan[::-1]
 return out

if __name__=="__main__":
 import random
 rng=random.Random(631)
 for n in range(2,10):
  for _ in range(40):
   M=[1<<i for i in range(n)]
   for _ in range(20):
    a,b=rng.sample(range(n),2);M[b]^=M[a]
   fs=transvections(M)
   for x in range(1<<n):
    y=x
    for u,v in fs:
     if (y&v).bit_count()&1:y^=u
    assert y==apply(M,x)
 print("exhaustive random GL(2..9,2) transvection reconstruction passed")
