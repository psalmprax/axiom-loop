"""Exact controlled-affine resynthesis by fixed-space expansion over GF(2).
Every replacement is proved by independent affine evaluation for both control values.
No measurement, conditional-classical or phase boundary is crossed.
"""
def bits(v):
 while v:
  b=v&-v;yield b.bit_length()-1;v^=b
def xor(v):
 r=0
 for x in v:r^=x
 return r
def parse(s):
 a=s.split()
 if not a or a[0] not in ('X','CX','SWAP','CCX','CSWAP') or 'if' in a:return None
 return a[0],tuple(int(x[1:]) for x in a[1:])
def emit(g):return ' '.join((g[0],*(f'q{x}' for x in g[1])))
def rowmul(A,B):return [xor(B[j] for j in bits(r)) for r in A]
def inv(A):
 n=len(A);A=A[:];B=[1<<i for i in range(n)]
 for k in range(n):
  j=next(j for j in range(k,n) if A[j]>>k&1)
  A[j],A[k]=A[k],A[j];B[j],B[k]=B[k],B[j]
  for j in range(n):
   if j!=k and A[j]>>k&1:A[j]^=A[k];B[j]^=B[k]
 assert A==[1<<i for i in range(n)]
 return B
def apply(A,x):return sum(((r&x).bit_count()%2)<<j for j,r in enumerate(A))
def nullspace(A,n):
 rows={}
 for r in A:
  while r:
   k=r.bit_length()-1
   if k in rows:r^=rows[k]
   else:rows[k]=r;break
 return [solve_vector(rows,1<<i) for i in range(n) if i not in rows]
def solve_vector(rows,v):
 for k,r in sorted(rows.items()):
  if (r&v).bit_count()%2:v^=1<<k
 return v
def solve_constraints(rows,n):
 piv={}
 for r,b in rows:
  while r:
   k=r.bit_length()-1
   if k in piv:
    s,c=piv[k];r^=s;b^=c
   else:piv[k]=(r,b);break
  if not r and b:return None
 v=0
 for k,(r,b) in sorted(piv.items()):
  if ((r&v).bit_count()%2)^b:v|=1<<k
 return v
def evaluate(gs,c,z,width):
 wires=[i for i in range(width) if i!=c];n=len(wires);idx={q:i for i,q in enumerate(wires)}
 R={q:1<<i for q,i in idx.items()};R[c]=z<<n
 def op(g):
  o,a=g
  if o=='X':R[a[0]]^=1<<n
  elif o=='CX':R[a[1]]^=R[a[0]]
  elif o=='SWAP':R[a[0]],R[a[1]]=R[a[1]],R[a[0]]
  elif o=='CCX':
   assert c in a[:2]
   if z:R[a[2]]^=R[next(x for x in a[:2] if x!=c)]
  elif o=='CSWAP':
   assert a[0]==c
   if z:R[a[1]],R[a[2]]=R[a[2]],R[a[1]]
  else:raise ValueError(g)
 for g in gs:op(g)
 assert R[c]==z<<n
 return [R[q]&((1<<n)-1) for q in wires],sum((R[q]>>n)<<i for i,q in enumerate(wires))
def linear_ops(A,w):
 n=len(A);M=A[:];G=[]
 for k in range(n):
  j=next(j for j in range(k,n) if M[j]>>k&1)
  if k!=j:M[k],M[j]=M[j],M[k];G.append(('SWAP',(w[k],w[j])))
  for j in range(n):
   if j!=k and M[j]>>k&1:M[j]^=M[k];G.append(('CX',(w[k],w[j])))
 return G[::-1]
def transvection(u,f,c,w):
 assert u and f and (u&f).bit_count()%2==0
 p=next(bits(u));L=[('CX',(w[p],w[j])) for j in bits(u^(1<<p))]
 # f is unchanged on non-pivot coordinates, and coefficient of pivot becomes 0.
 f&=~(1<<p);q=next(bits(f));B=[('CX',(w[j],w[q])) for j in bits(f^(1<<q))]
 return L+B+[('CCX',(c,w[q],w[p]))]+B[::-1]+L[::-1]
def synth(gs,c,width):
 """Return an exact permutation and ranks for a fixed-control affine block.

 Nonlinear operations must share the same unchanged control. No measurement
 or phase operations are admitted. This is a research primitive, not an
 automatic circuit rewrite or competition score guarantee.
 """
 gs=list(gs)
 if not isinstance(width,int) or width<2 or not isinstance(c,int) or not 0<=c<width:
  raise ValueError("invalid width or control")
 if any(not valid(g,c,width) for g in gs):
  raise ValueError("unsupported operation or invalid wires for fixed control")
 w=[i for i in range(width) if i!=c];n=len(w);I=[1<<i for i in range(n)]
 A,a=evaluate(gs,c,0,width);B,b=evaluate(gs,c,1,width)
 R=rowmul(B,inv(A));d=b^apply(R,a)
 seq=[];rank_history=[]
 while R!=I:
  fixed=nullspace([x^y for x,y in zip(R,I)],n)
  v=next(1<<k for k in range(n) if apply(R,1<<k)!=(1<<k))
  rv=apply(R,v);u=v^rv
  f=solve_constraints([(x,0) for x in fixed]+[(v,1),(rv,1)],n)
  assert f is not None
  T=[r^(f if u>>i&1 else 0) for i,r in enumerate(I)]
  assert rowmul(T,T)==I
  R=rowmul(T,R);seq.append((u,f));rank_history.append(n-len(fixed))
 assert len(seq)==rank_history[0] if rank_history else not seq
 out=linear_ops(A,w)+[('X',(w[j],)) for j in bits(a)]
 for u,f in reversed(seq):out+=transvection(u,f,c,w)
 out += [('CX',(c,w[j])) for j in bits(d)]
 if evaluate(out,c,0,width)!=(A,a) or evaluate(out,c,1,width)!=(B,b):
  raise ArithmeticError("controlled-affine equivalence check failed")
 return out,rank_history
def valid(g,c,width=None):
 if not isinstance(g,(tuple,list)) or len(g)!=2:return False
 o,a=g
 arity={'X':1,'CX':2,'SWAP':2,'CCX':3,'CSWAP':3}
 if o not in arity or len(a)!=arity[o] or len(set(a))!=len(a):return False
 if any(not isinstance(q,int) or q<0 or (width is not None and q>=width) for q in a):return False
 if o=='X':return a[0]!=c
 if o=='CX':return a[1]!=c
 if o=='SWAP':return c not in a
 if o=='CCX':return c in a[:2]
 return a[0]==c
