import numpy as np
from reciprocal_math import *
def test_bijective_involution():
 rng=np.random.default_rng(20261231145571)
 s=rng.integers(0,Q,(32,70));b=rng.integers(0,Q,(32,M))
 s1,b1=transport(s,b);s2,b2=transport(s1,b1)
 assert np.array_equal(s,s2)and np.array_equal(b,b2)
 assert set(A)==set(range(1,Q))
def test_all_sites_duality_basis():
 # Each site has 12 independent input/mask basis coordinates.
 for i in range(12):
  e=vmul(1<<i,A[71*np.arange(M)%M])
  for k in range(12):
   # m'=transposed multiplication by x^-71.
   mm=np.bitwise_or.reduce((PAR[(1<<k)&cols]<<np.arange(12)[None,:]),axis=1)
   assert np.all(PAR[e&mm]==(i==k))
def test_signed_moments():
 rng=np.random.default_rng(555019)
 for w in range(36):
  js=rng.choice(M,w,replace=False);e=rng.integers(1,Q,w);b=rng.integers(0,Q,(1,M))
  s=np.bitwise_xor.reduce(vmul(e[None,:],A[np.arange(1,71)[:,None]*js[None,:]%M]),axis=1,initial=0)[None,:]
  ss,bb=transport(s,b);e1=vmul(e,A[71*js%M]);j1=(-js)%M
  s1=np.bitwise_xor.reduce(vmul(e1[None,:],A[np.arange(1,71)[:,None]*j1[None,:]%M]),axis=1,initial=0)
  assert np.array_equal(s1,ss[0])
  assert np.bitwise_xor.reduce(PAR[b[0,js]&e],initial=0)==np.bitwise_xor.reduce(PAR[bb[0,j1]&e1],initial=0)
def test_wrong_forward_dual_rejected():
 x=37;mask=1025
 j=next(j for j in range(1,M)if any(PAR[vmul(e,A[71*j%M])&vmul(mask,A[71*j%M])]!=PAR[e&mask]for e in (1,2,4,8)))
 assert j>0
