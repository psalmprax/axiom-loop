import numpy as np
from pathlib import Path
D=Path(__file__).parent
p=4179;A=np.ones(4095,dtype=np.int64)
for i in range(1,4095):
 a=int(A[i-1])<<1;A[i]=a^p if a&4096 else a
L=np.zeros(4096,dtype=np.int64);L[A]=np.arange(4095)
def mul(a,b):return np.where((a!=0)&(b!=0),A[(L[a]+L[b])%4095],0)
def div(a,b):
 assert np.all(b!=0);return np.where(a!=0,A[(L[a]-L[b])%4095],0)
def trace(a):
 a=np.asarray(a);s=a.copy();x=a.copy()
 for _ in range(11):x=mul(x,x);s^=x
 assert np.all(s<=1);return s
D2=np.zeros(4096,dtype=np.int64)
for j in range(12):D2|=trace(mul(np.arange(4096),1<<j))<<j
DUAL=np.empty(4096,dtype=np.int64);DUAL[D2]=np.arange(4096)
def planes(v):return np.array([np.sum((((v>>np.uint64(i))&1)<<(np.arange(v.shape[-1],dtype=np.uint64)[None,:])),axis=-1).astype('int64') for i in range(64)])
M=planes(np.fromfile(D/'input-mask-u64.bin',dtype='uint64').reshape(4095,12));raw=np.fromfile(D/'mask-10962206.bin',dtype='uint64');R=planes(raw[:49140].reshape(4095,12));pivot=planes(raw[49447:49459].reshape(1,-1))[:,0]
x=np.loadtxt(D/'scan-masks.tsv',dtype=int);w=np.sort(x[:,2:14],axis=1);reg=w[:,0]<49140;idx=np.sort(w[reg,0]//12);missing=np.array(sorted(set(range(4095))-set(idx)));points=A[missing]
# weighted interpolation fixed mask raw values; degree <=70 zero const
Y=div(DUAL[M[:,missing]],points[None,:]);C=Y.copy()
for k in range(1,70):C[:,k:]=div(C[:,k:]^C[:,k-1:-1],(points[k:]^points[:-k])[None,:])
P=np.tile(C[:,-1,None],(1,4095))
for j in range(68,-1,-1):P=mul(P,(A^points[j])[None,:])^C[:,j,None]
E=D2[mul(P,A[None,:])]^M
# test if fixed raw masks direct up to basis: compare zero patterns with actual registered words.
print('missing',missing.tolist(),'actual raw match',int(np.sum(R[:,idx]==E[:,idx])),'total',len(idx)*64,'pivot',pivot[:8]);print('fixed zeros',np.sum(E[:,idx]==0,axis=1).tolist(),'actual zeros',np.sum(R[:,idx]==0,axis=1).tolist())
# For assumed pivot=first physical x=1, use normalized t_i=D(E_i)/B_i.
B=A.copy()
for j in missing[1:]:B=mul(B,A^A[j])
t=div(DUAL[E[:,idx]],B[None,idx]);normalized=np.zeros_like(R);normalized[:,idx]=t
# actual R if normalized coefficient post adaptive = t_i + selected fixed t, possibly raw bit-reversed or scaled.
rev=np.array([int(f'{i:012b}'[::-1],2)for i in range(4096)],dtype=np.int64)
for s in ('R','rev','dual','dualrev','D2'):
 Z={'R':R,'rev':rev[R],'dual':DUAL[R],'dualrev':DUAL[rev[R]],'D2':D2[R]}[s];d=Z[:,idx]^t;print(s,'all same shifts',sum(np.all(d==d[:,0,None],axis=1)),'mean mode',np.mean([np.bincount(v,minlength=4096).max()for v in d]))
# Compare actual zero sets to predicted most frequent normalized t, allowing arbitrary tie.
for pv in missing:
 # candidate pivot: all B_i differs from B pivot0 by ratio x/(x?)
 g=mul(B[None,idx],(A[idx]^A[missing[0]])[None,:]);bp=div(g,(A[idx]^A[pv])[None,:])
 W=div(DUAL[E[:,idx]],bp)
 matches=0;good=0
 for lane in range(64):
  z=np.flatnonzero(R[lane,idx]==0)
  if len(z) and np.all(W[lane,z]==W[lane,z[0]]):matches+=1;good+=int(np.sum(W[lane]==W[lane,z[0]])==len(z))
 if matches>5:print('pv',pv,'same t zeros',matches,'exact zero sets',good)
