"""Block reciprocal quotient with truncated Karatsuba over characteristic two.
Only classical functionality is claimed; counts are scalar-product schedules,
not quantum gate counts. No reconstruction of error values or roots.
"""
import numpy as np
from functools import lru_cache

@lru_cache(None)
def product_count(n,k,base=4):
    if k<=0:return 0
    k=min(k,2*n-1)
    if n<=base:return sum(min(n,k-i) for i in range(min(n,k)))
    h=n//2
    return product_count(h,k,base)+product_count(h,max(0,k-h),base)+product_count(h,max(0,k-h),base)

def low_product(F,a,b,k,base=4):
    """Power-of-two padded equal-size polynomial product modulo z**k.
    The high product is also needed for the middle Karatsuba term.
    """
    n=1<<(max(len(a),len(b))-1).bit_length()
    if k<=0:return np.zeros(0,dtype=np.int64)
    x=np.pad(a,(0,n-len(a)));y=np.pad(b,(0,n-len(b)))
    def rec(a,b,k):
        n=len(a)
        if k<=0:return np.zeros(0,dtype=np.int64)
        if n<=base:
            v=np.zeros(k,dtype=np.int64)
            for i in range(min(n,k)):
                j=min(n,k-i);v[i:i+j]^=F.mul(a[i],b[:j])
            return v
        h=n//2
        if k<=h:return rec(a[:h],b[:h],k)
        z0=rec(a[:h],b[:h],min(k,2*h-1))
        z2=rec(a[h:],b[h:],min(k-h,2*h-1))
        z1=rec(a[:h]^a[h:],b[:h]^b[h:],min(k-h,2*h-1))
        v=np.zeros(k,dtype=np.int64);v[:len(z0)]^=z0
        j=len(z1);v[h:h+j]^=z1^z0[:j]^z2[:j]
        j=min(len(z2),k-2*h)
        if j>0:v[2*h:2*h+j]^=z2[:j]
        return v
    return rec(x,y,k)

def count_exact(n,k,base=4):
    n=1<<(n-1).bit_length()
    return product_count(n,k,base)

def inverse_series(F,B,L):
    if B[0]!=1:raise ValueError('nonunit series')
    inv=np.zeros(L,dtype=np.int64);inv[0]=1
    for j in range(1,L):inv[j]=np.bitwise_xor.reduce(F.mul(B[1:j+1],inv[j-1::-1]))
    return inv

def block_remainder(F,coeff,P):
    L=len(P)-1
    if not L:return np.empty(0,dtype=np.int64)
    rev_inv=inverse_series(F,P[::-1],L)
    pad=(-len(coeff))%L
    a=np.pad(np.asarray(coeff,dtype=np.int64),(0,pad)).reshape(-1,L)
    r=a[-1].copy()
    for block in a[-2::-1]:
        quo=low_product(F,r[::-1],rev_inv,L)[::-1]
        r=block^low_product(F,quo,P[:-1],L)
    return r

def direct_phase(F,s,mask,dual):
    P=F.locator(s);L=len(P)-1
    if not L:return 0
    c=np.roll(F.fft(dual[mask],-1),-1)
    r=block_remainder(F,c,P)
    return int(F.trace(np.bitwise_xor.reduce(F.mul(r,s[:L]))))
