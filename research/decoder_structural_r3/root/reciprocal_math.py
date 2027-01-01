"""Exact reciprocal GF(4096) chart. No simulator dependency."""
import numpy as np
M=4095;Q=4096
def mul(x,y):
 z=0
 while y:
  if y&1:z^=x
  x<<=1
  if x&Q:x^=0x1053
  y>>=1
 return z
xs=[1]
for j in range(1,M):xs.append(mul(xs[-1],2))
A=np.array(xs);L=np.zeros(Q,dtype=int);L[A]=np.arange(M)
def vmul(a,b):return np.where((a!=0)&(b!=0),A[(L[a]+L[b])%M],0)
PAR=np.array([i.bit_count()&1 for i in range(Q)])
v=np.arange(Q);site=(-np.arange(M))%M
# e'=e*x^71. Mask m' at reciprocal site is transpose of multiplication by x^-71.
cols=vmul(A[(-71*np.arange(M))%M,None],1<<np.arange(12)[None,:])
def transport(s,b):
 n=len(s);bb=np.zeros_like(b)
 for i in range(12):bb[:,site]|=(PAR[b&cols[:,i]]<<i)
 return s[:,::-1].copy(),bb
