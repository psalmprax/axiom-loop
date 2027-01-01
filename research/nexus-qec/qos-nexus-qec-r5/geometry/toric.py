"""Periodic checkerboard surface memory: two logical qubits with d^2 data and d^2 syndrome ancillas."""
import stim
from collections import defaultdict

def rank(words):
 b={}
 for x in words:
  while x:
   i=x.bit_length()-1
   if i in b:x^=b[i]
   else:b[i]=x;break
 return len(b)
def dot(x,y):return (x&y).bit_count()%2

def cells(d):
 assert d>=4 and not d%2
 idx=lambda x,y:(x%d)+d*(y%d)
 q=lambda x,y:d*d+idx(x,y)
 offsets=((1,1),(0,1),(1,0),(0,0))
 X=[];Z=[]
 for y in range(d):
  for x in range(d):
   cell=(q(x,y),x,y,tuple(idx(x+dx,y+dy)for dx,dy in offsets))
   (X if (x+y)%2==0 else Z).append(cell)
 return X,Z

def check_geometry(d):
 X,Z=cells(d);n=d*d
 hx=[sum(1<<j for j in c[3])for c in X];hz=[sum(1<<j for j in c[3])for c in Z]
 rx,rz=rank(hx),rank(hz);assert rx==rz==n//2-1
 assert all(not dot(a,b)for a in hx for b in hz)
 # Dual basis: X row, X col; Z col, Z row.
 row=sum(1<<x for x in range(d));col=sum(1<<(d*y)for y in range(d));lx=[row,col];lz=[col,row]
 assert all(not dot(a,b)for a in lx for b in hz)and all(not dot(a,b)for a in lz for b in hx)
 assert all(dot(a,b)==(i==j)for i,a in enumerate(lx)for j,b in enumerate(lz))
 assert rank(hx+lx)==rx+2 and rank(hz+lz)==rz+2
 # Exact CSS distance via normalizer cycle graph. Each data qubit is edge between two opposite checks.
 distances={}
 for name,H,L in [('X',hz,lz),('Z',hx,lx)]:
  adj=defaultdict(list)
  for j in range(n):
   ends=[i for i,h in enumerate(H)if h>>j&1];assert len(ends)==2
   tag=sum(((l>>j)&1)<<i for i,l in enumerate(L));u,v=ends
   adj[u].append((v,tag));adj[v].append((u,tag))
  # BFS in 4-fold homology cover: shortest nonzero-tag closed walk over every start.
  from collections import deque
  best=n
  for start in range(len(H)):
   todo=deque([(start,0,0)]);seen={(start,0)}
   while todo:
    u,t,dist=todo.popleft()
    if u==start and t:best=min(best,dist);break
    for v,l in adj[u]:
     nt=t^l
     if (v,nt)not in seen:seen.add((v,nt));todo.append((v,nt,dist+1))
  assert best==d,(name,best,d);distances[name]=best
 return dict(n=n,k=n-rx-rz,rank_x=rx,rank_z=rz,check_pairs=len(hx)*len(hz),distance=distances,hx=hx,hz=hz,logical_x=lx,logical_z=lz)

def circuit(d,basis,p,rounds=None):
 if basis not in('x','z'):raise ValueError(basis)
 n=d*d;rounds=d if rounds is None else rounds;X,Z=cells(d);C=stim.Circuit();A=sorted(c[0]for c in X+Z);data=list(range(n));xa=[c[0]for c in X];known=X if basis=='x'else Z
 for y in range(d):
  for x in range(d):C.append('QUBIT_COORDS',[x+d*y],[2*x,2*y]);C.append('QUBIT_COORDS',[n+x+d*y],[2*x+1,2*y+1])
 C.append('RX'if basis=='x'else'R',data);C.append('Z_ERROR'if basis=='x'else'X_ERROR',data,p);C.append('R',A);C.append('X_ERROR',A,p)
 for r in range(rounds):
  C.append('TICK');C.append('DEPOLARIZE1',data,p);C.append('H',xa);C.append('DEPOLARIZE1',xa,p);C.append('TICK')
  for a,b in zip(range(4),(0,2,1,3)):
   pairs=[]
   for anc,x,y,ds in X:pairs.extend((anc,ds[a]))
   for anc,x,y,ds in Z:pairs.extend((ds[b],anc))
   assert len(set(pairs))==len(pairs)==2*n
   C.append('CX',pairs);C.append('DEPOLARIZE2',pairs,p);C.append('TICK')
  C.append('H',xa);C.append('DEPOLARIZE1',xa,p);C.append('TICK');C.append('X_ERROR',A,p);C.append('MR',A);C.append('X_ERROR',A,p)
  for anc,x,y,ds in (X+Z if r else known):
   m=anc-n-n
   C.append('DETECTOR',[stim.target_rec(m)]+([stim.target_rec(m-n)]if r else []),[2*x+1,2*y+1,r])
 C.append('Z_ERROR'if basis=='x'else'X_ERROR',data,p);C.append('MX'if basis=='x'else'M',data)
 for anc,x,y,ds in known:C.append('DETECTOR',[stim.target_rec(j-n)for j in ds]+[stim.target_rec(anc-3*n)],[2*x+1,2*y+1,rounds])
 for i,line in enumerate((list(range(d)),list(range(0,n,d)))):C.append('OBSERVABLE_INCLUDE',[stim.target_rec(j-n)for j in line],i)
 return C
