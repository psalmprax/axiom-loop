"""Twisted checkerboard toric lattice quotient (w,0),(s,h) with even parity."""
from collections import defaultdict,deque
import stim

def rank(words):
 b={}
 for x in words:
  while x:
   i=x.bit_length()-1
   if i in b:x^=b[i]
   else:b[i]=x;break
 return len(b)
def dot(x,y):return (x&y).bit_count()%2

class Geometry:
 def __init__(self,w,h,s):
  if type(w)is not int or type(h)is not int or type(s)is not int or w<2 or h<1 or not 0<=s<w or w%2 or (h+s)%2:raise ValueError('invalid parity-preserving HNF lattice')
  self.w,self.h,self.s=w,h,s;self.n=w*h;self.cells={i:[]for i in (0,1)}
  for y in range(h):
   for x in range(w):
    ds=tuple(self.index(x+dx,y+dy)for dx,dy in ((1,1),(0,1),(1,0),(0,0)))
    if len(set(ds))!=4:raise ValueError('degenerate plaquette')
    self.cells[(x+y)%2].append((self.n+self.index(x,y),x,y,ds))
  self.checks=[[sum(1<<j for j in c[3])for c in self.cells[i]]for i in (0,1)];r=[rank(H)for H in self.checks]
  if self.n-r[0]-r[1]!=2 or r!=[self.n//2-1]*2:raise ValueError('invalid code rank')
  if any(dot(x,z)for x in self.checks[0]for z in self.checks[1]):raise ValueError('invalid CSS commutation')
  self.logical=[];self.graphs=[];self.distance=[]
  for typ in (0,1):
   # For an edge (data), identify both incident checks of this type, with
   # covering translations to a common unwrapped sheet. XOR seam winding
   # tags are the two closed-cycle homology parities.
   idx={c[0]-self.n:i for i,c in enumerate(self.cells[typ])};adj=[[]for _ in idx];logical=[0,0]
   for y in range(h):
    for x in range(w):
     j=self.index(x,y);ends=[]
     for dx,dy in ((0,0),(0,-1),(-1,0),(-1,-1)):
      a,b=x+dx,y+dy
      if (a+b)%2!=typ:continue
      u,v,k,l=self.canon(a,b);ends.append((idx[u+v*w],k&1,l&1))
     if len(ends)!=2 or ends[0][0]==ends[1][0]:raise ValueError('degenerate edge')
     (u,a,b),(v,c,d)=ends;t=(a^c)+2*(b^d);adj[u].append((v,t));adj[v].append((u,t))
     for k in range(2):
      if t>>k&1:logical[k]|=1<<j
   if any(dot(x,z)for x in logical for z in self.checks[1-typ]):raise ValueError('logical fails commutation')
   if rank(self.checks[typ]+logical)!=r[typ]+2:raise ValueError('nontrivial logical basis absent')
   self.logical.append(logical);self.graphs.append(adj)
   best=self.n
   for start in range(len(adj)):
    todo=deque([(start,0,0)]);seen={(start,0)}
    while todo:
     u,t,k=todo.popleft()
     if u==start and t:best=min(best,k);break
     for v,l in adj[u]:
      if (v,t^l)not in seen:seen.add((v,t^l));todo.append((v,t^l,k+1))
   self.distance.append(best)
  gram=[[dot(x,z)for z in self.logical[1]]for x in self.logical[0]]
  if (gram[0][0]*gram[1][1])^(gram[0][1]*gram[1][0])!=1:raise ValueError('degenerate logical pairing')
  self.gram=gram;self.rank=r
 def canon(self,x,y):
  b,y=divmod(y,self.h);a,x=divmod(x-b*self.s,self.w);return x,y,a,b
 def index(self,x,y):
  a,b,*_=self.canon(x,y);return a+self.w*b
 def certificate(self):return dict(w=self.w,h=self.h,s=self.s,data=self.n,k=2,physical=2*self.n,physical_per_lane=self.n,distance=self.distance,rank=self.rank,checks=self.checks,logical_masks=self.logical,pairing=self.gram)
 def circuit(self,basis,rounds,order=(0,1,2,3)):
  """Native RX/MRX ideal extraction, source can be passed directly to R5 noisy scheduler."""
  if basis not in('x','z')or rounds<1 or sorted(order)!=list(range(4)):raise ValueError('invalid circuit')
  n=self.n;X,Z=self.cells[0],self.cells[1];typ=basis=='z';known=self.cells[typ];C=stim.Circuit();A=list(range(n,2*n));data=list(range(n));xset={c[0]for c in X}
  import itertools
  for y in range(self.h):
   for x in range(self.w):C.append('QUBIT_COORDS',[self.index(x,y)],[2*x,2*y]);C.append('QUBIT_COORDS',[n+self.index(x,y)],[2*x+1,2*y+1])
  C.append('RX'if basis=='x'else'R',data)
  for isx,ts in itertools.groupby(A,lambda j:j in xset):C.append('RX'if isx else'R',list(ts))
  pairs0=[]
  for a,b in zip(range(4),(0,2,1,3)):
   pairs=[]
   for anc,x,y,ds in X:pairs.extend((anc,ds[a]))
   for anc,x,y,ds in Z:pairs.extend((ds[b],anc))
   if len(set(pairs))!=len(pairs)or len(pairs)!=2*n:raise ValueError('CX tick collision')
   pairs0.append(pairs)
  for r in range(rounds):
   C.append('TICK')
   for a in order:C.append('CX',pairs0[a]);C.append('TICK')
   for isx,ts in itertools.groupby(A,lambda j:j in xset):C.append('MRX'if isx else'MR',list(ts))
   for anc,x,y,ds in (X+Z if r else known):
    m=anc-2*n;C.append('DETECTOR',[stim.target_rec(m)]+([stim.target_rec(m-n)]if r else []),[2*x+1,2*y+1,r])
  C.append('MX'if basis=='x'else'M',data)
  for anc,x,y,ds in known:C.append('DETECTOR',[stim.target_rec(j-n)for j in ds]+[stim.target_rec(anc-3*n)],[2*x+1,2*y+1,rounds])
  for k,mask in enumerate(self.logical[typ]):C.append('OBSERVABLE_INCLUDE',[stim.target_rec(j-n)for j in range(n)if mask>>j&1],k)
  return C
