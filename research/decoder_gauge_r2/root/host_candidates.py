import sys,itertools,numpy as np
from pathlib import Path
# independent exact field, use actual prefix input only as a panel, not tuning.
P=4179;A=np.ones(4095,dtype=np.int64)
for i in range(1,4095):
 a=int(A[i-1])<<1;A[i]=a^P if a&4096 else a
L=np.zeros(4096,dtype=np.int64);L[A]=np.arange(4095)
def mul(a,b):return np.where((a!=0)&(b!=0),A[(L[a]+L[b])%4095],0)
def div(a,b):return np.where(a!=0,A[(L[a]-L[b])%4095],0)
def trace(a):
 y=a.copy();x=a.copy()
 for _ in range(11):x=mul(x,x);y^=x
 return y
D2=np.zeros(4096,dtype=np.int64)
for j in range(12):D2|=trace(mul(np.arange(4096),1<<j))<<j
DUAL=np.empty(4096,dtype=np.int64);DUAL[D2]=np.arange(4096)
G=A.copy()
for a in A[:68]:G=mul(G,A^a)
assert not G[:68].any()and all(G[68:])
def load(p):
 data=np.fromfile(p,dtype='uint64')[:49140].reshape(4095,12);v=np.zeros((64,4095),dtype=np.int64)
 for i in range(64):v[i]=np.sum((((data>>np.uint64(i))&1)<<(np.arange(12,dtype=np.uint64)[None,:])),axis=1).astype('int64')
 return v
N=16
# disjoint predeclared coordinate indices: uniform cyclic spacing outside 68 anchors
indices=[68+(4027*j)//N for j in range(N)]
M=load(Path(sys.argv[1]));R=div(DUAL[M[:,68:]],G[None,68:]);old=np.sum(R==0,axis=1);best=old.copy();arg=np.zeros((len(M),2),dtype=np.int64)
for i,j in itertools.combinations(indices,2):
 b=div(R[:,i-68]^R[:,j-68],A[i]^A[j]);a=R[:,i-68]^mul(b,A[i]);hits=np.sum(R==a[:,None]^mul(b[:,None],A[None,68:]),axis=1);m=hits>best;best[m]=hits[m];arg[m,0]=a[m];arg[m,1]=b[m]
print('indices',indices,'total gain zeros',int((best-old).sum()),'wins',int((best>old).sum()),'old/new',old.tolist(),best.tolist());np.savez('best/root/host_panel.npz',indices=indices,old=old,best=best,coeff=arg)
