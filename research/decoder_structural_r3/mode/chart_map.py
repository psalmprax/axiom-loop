from narrow_gauge import *
pv=2730
B=A.copy()
for j in missing[missing!=pv]:B=mul(B,A^A[j])
W=div(DUAL[E[:,idx]],B[None,idx]);x=np.fromfile(D/'mask-4490223.bin',dtype='uint64');R1=planes(x[:49140].reshape(4095,12));
# Recover linear map of W to raw R1 at each position by 64 lanes, validate all.
def cols_fit(X,Y):
 basis=np.zeros(12,dtype=np.int64);out=np.zeros(12,dtype=np.int64)
 for a,b in zip(X,Y):
  a=int(a);b=int(b)
  for i in range(11,-1,-1):
   if a>>i&1:
    if basis[i]:a^=int(basis[i]);b^=int(out[i]);continue
    basis[i]=a;out[i]=b;break
  else:assert b==0
 assert np.all(basis)
 col=[]
 for i in range(12):
  a=1<<i;b=0
  for j in range(11,-1,-1):
   if a>>j&1:a^=int(basis[j]);b^=int(out[j])
  assert a==0;col.append(b)
 return tuple(col)
from collections import Counter
maps=[]
for j,i in enumerate(idx):maps.append(cols_fit(W[:,j],R1[:,i]))
print('maps histogram',Counter(maps).most_common(10));print('distinct',len(set(maps)))
# check whether post changes same registered word XOR only lower6 bits and uniform t transform.
diff=R1[:,idx]^R[:,idx];print('diff unique per lane', [len(set(v))for v in diff[:10]], 'sample',diff[0,:20]);print('diff high bits zero count',np.sum(diff>>6==0),diff.size)
# exact actual t inferred from zero sets
T=np.array([W[lane,np.flatnonzero(R[lane,idx]==0)[0]] for lane in range(64)]);print('actual selected t',T[:10]);
P0=maps[0]
def apply(cols,x):
 y=np.zeros_like(x)
 for i,c in enumerate(cols):y^=np.where((x>>i)&1,c,0)
 return y
print('post pred first map',np.sum(apply(P0,W^T[:,None])==R[:,idx]),W.size);print('all post pred',sum(np.sum(apply(c,W[:,j]^T)==R[:,i])for j,(i,c) in enumerate(zip(idx,maps))),W.size)
print('shift maps',Counter(tuple(apply(c,T).tolist())for c in maps).most_common(3));np.savez(D/'narrow-chart-map.npz',indices=idx,columns=np.array(maps),selected_t=T,B=B,pivot=pivot,missing=missing)
