import itertools
import numpy as np
from adaptive_gauge import A,D2,DUAL,G,P,mul,div,trace,INDICES,PAIRS
from sorted_mode import B,BC

def test_all_field_trace_pairing():
 assert len(set(A))==4095 and len(set(D2))==4096
 assert np.array_equal(DUAL[D2],np.arange(4096))
 for bit in range(12):
  assert np.array_equal((D2>>bit)&1,trace(mul(np.arange(4096),1<<bit)))

def test_polynomial_anchor_and_all_coefficient_phase():
 assert len(P)==70 and len(BC)==71 and P[0]==BC[0]==0
 x=np.zeros_like(A)
 for c in reversed(P):x=mul(x,A)^c
 assert np.array_equal(x,G) and not G[:68].any() and G[68:].all()
 y=np.zeros_like(A)
 for c in reversed(BC):y=mul(y,A)^c
 assert np.array_equal(y,B) and not B[:69].any() and B[69:].all()
 for i in range(12):
  v=1<<i
  for s in (P,BC):
   val=np.zeros_like(A)
   for c in reversed(s):val=mul(val,A)^mul(c,v)
   assert np.array_equal(val,mul(G if s is P else B,v))

def test_clipped_compare_and_fixed_portfolio():
 a=np.arange(4028);clip=np.minimum(a,16)
 assert not np.any((clip[:,None]>clip[None,:])&(a[:,None]<=a[None,:]))
 assert len(INDICES)==16 and len(set(PAIRS))==120
 for i,j in PAIRS:assert i>=68 and i<j<4095

def test_two_dimensional_phase_identity():
 rng=np.random.default_rng(202612311427)
 g=np.asarray(P,dtype=np.int64)
 for w in range(36):
  for _ in range(4):
   pos=rng.choice(4095,w,replace=False);e=rng.integers(1,4096,w)
   a,b=map(int,rng.integers(0,4096,2))
   shifted=mul(G[pos],a^mul(b,A[pos]))
   direct=int(np.bitwise_xor.reduce(trace(mul(e,shifted)),initial=0))
   syn=np.array([np.bitwise_xor.reduce(mul(e,A[(pos*k)%4095]),initial=0) for k in range(1,71)])
   coeff=np.zeros(71,dtype=np.int64);coeff[:70]^=mul(g,a);coeff[1:]^=mul(g,b)
   actual=int(trace(np.array(np.bitwise_xor.reduce(mul(coeff[1:],syn),initial=0))))
   assert direct==actual

def test_bitonic_network():
 for n in (2,4,8,16):
  rng=np.random.default_rng(n)
  examples=list(itertools.product(range(2),repeat=n))if n<=8 else rng.integers(0,4096,(128,n))
  for v in examples:
   x=list(v);k=2
   while k<=n:
    j=k//2
    while j:
     for i in range(n):
      l=i^j
      if l>i:
       a,b=(i,l)if i&k==0 else (l,i)
       if x[a]>x[b]:x[a],x[b]=x[b],x[a]
     j//=2
    k*=2
   assert x==sorted(v)
