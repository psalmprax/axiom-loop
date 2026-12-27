"""Small exact dense reference, independent of proposal code.

Raw Z[zeta8] coefficient tuples, zeta8^4=-1, dyadic denominator. No
floating arithmetic in semantics, no polynomial/Clifford or affine shortcut.
Only intentionally small n; independent exhaustive basis enumeration.
"""
from functools import reduce
from itertools import product
Z=(0,0,0,0);ONE=(1,0,0,0);SQRT2=(0,1,0,-1)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def neg(a):return tuple(-x for x in a)
def mul(a,b):
 c=[0]*4
 for i,x in enumerate(a):
  for j,y in enumerate(b):
   k=i+j;c[k%4]+=x*y*(1 if k<4 else -1)
 return tuple(c)
def phase(k):
 k%=8;a=[0]*4;a[k%4]=1 if k<4 else -1;return tuple(a)
def conj(a):return (a[0],-a[3],-a[2],-a[1])
def canon(a,d):
 if not any(a):return {'coeffs':[0]*4,'exp':0}
 while d>0 and all(x%2==0 for x in a):a=tuple(x//2 for x in a);d-=1
 return {'coeffs':list(a),'exp':d}
def masks(n,g):
 if not isinstance(g,(tuple,list)) or not g:raise ValueError('gate')
 op=g[0];args=g[1:];arity={'H':1,'X':1,'Z':1,'Y':1,'S':1,'SDG':1,'T':1,'TDG':1,'CX':2,'CZ':2,'SWAP':2,'CCX':3,'CCZ':3}
 if op=='RZ8':
  if len(args)!=2 or type(args[0]) is not int or not 0<=args[0]<n or type(args[1]) is not int:raise ValueError('RZ8')
  return op,1<<args[0],args[1]
 if op not in arity or len(args)!=arity[op] or any(type(q) is not int or not 0<=q<n for q in args) or len(set(args))!=len(args):raise ValueError('gate domain')
 return (op,*(1<<q for q in args))
def run(n,gates,initial=0):
 if type(n) is not int or not 1<=n<=10 or type(initial) is not int or not 0<=initial<1<<n:raise ValueError('dense oracle domain')
 a=[Z]*(1<<n);a[initial]=ONE;d=0
 for g in gates:
  op,m,*r=masks(n,g);b=a.copy()
  if op=='H':
   for i in range(len(a)):
    if i&m:continue
    b[i]=mul(add(a[i],a[i|m]),SQRT2);b[i|m]=mul(add(a[i],neg(a[i|m])),SQRT2)
   d+=1
  elif op in ('X','Y'):
   for i,x in enumerate(a):b[i^m]=mul(x,phase(2 if not i&m else -2)) if op=='Y' else x
  elif op in ('Z','S','SDG','T','TDG','RZ8'):
   k=r[0] if op=='RZ8' else {'Z':4,'S':2,'SDG':-2,'T':1,'TDG':-1}[op]
   for i,x in enumerate(a):
    if i&m:b[i]=mul(x,phase(k))
  elif op in ('CX','CCX','SWAP'):
   for i,x in enumerate(a):
    j=i
    if op=='CX' and i&m:j^=r[0]
    elif op=='CCX' and i&m and i&r[0]:j^=r[1]
    elif op=='SWAP' and bool(i&m)!=bool(i&r[0]):j^=m|r[0]
    b[j]=x
  elif op in ('CZ','CCZ'):
   mask=m|reduce(int.__or__,r)
   for i,x in enumerate(a):
    if i&mask==mask:b[i]=neg(x)
  else:raise ValueError(op)
  a=b
  # globally reduce denominator; exact, no amplitude threshold
  while d and all(v%2==0 for x in a for v in x):a=[tuple(v//2 for v in x) for x in a];d-=1
 return a,d
def probability(s,index):
 a,d=s;return canon(mul(conj(a[index]),a[index]),2*d)
def amplitude(s,index):
 a,d=s;return canon(a[index],d)
def marginal(s,fixed):
 a,d=s;v=Z
 for i,x in enumerate(a):
  if all((i>>q)&1==bit for q,bit in fixed.items()):v=add(v,mul(conj(x),x))
 return canon(v,2*d)
def pauli(s,label):
 a,d=s;xmask=sum(1<<j for j,c in enumerate(label) if c in 'XY');zmask=sum(1<<j for j,c in enumerate(label) if c in 'ZY');p=2*label.count('Y');v=Z
 for i,x in enumerate(a):v=add(v,mul(mul(conj(a[i^xmask]),x),phase(p+4*((i&zmask).bit_count()%2))))
 return canon(v,2*d)
def truth(n,gates):
 """Classical reversible basis map independently via dense one-hot simulation."""
 out=[]
 for initial in range(1<<n):
  v,d=run(n,gates,initial);nz=[i for i,a in enumerate(v) if any(a)]
  if len(nz)!=1 or probability((v,d),nz[0])!=canon(ONE,0):raise ValueError('not classical basis map')
  out.append(nz[0])
 if sorted(out)!=list(range(1<<n)):raise ValueError('nonbijective')
 return out
