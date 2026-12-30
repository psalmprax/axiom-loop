"""Independent literal Newton exterior series; no moment or virtual-line APIs imported.
For rational coefficients use denominator/factorial scaling, preserving integer operations."""
from fractions import Fraction
from functools import lru_cache
from math import comb,lcm,factorial

@lru_cache(None)
def powers(d,k):
    # coefficient (ε^m) of ((1+ε)^k−1)^i, i=0..d.
    b=[0]+[comb(k,j) if j<=k else 0 for j in range(1,d+1)]
    a=[1]+[0]*d;A=[a]
    for i in range(1,d+1):
        a=[sum(a[j]*b[m-j] for j in range(m)) for m in range(d+1)]
        A.append(a)
    return tuple(tuple(A[i][m] for i in range(1,m+1))for m in range(1,d+1))
def literal(c,r,need_top=False):
    d=len(c);L=lcm(*(x.denominator if isinstance(x,Fraction) else 1 for x in c))
    C=[int(x*L)for x in c];integral=L==1;E=[[1]+[0]*d];P=[None];cnt=0;limit=max(1,r+d)
    top=None
    for k in range(1,limit+1):
        M=powers(d,k)
        P.append([r*L]+[sum(v*x for v,x in zip(M[m-1],C))for m in range(1,d+1)])
        a=[0]*(d+1)
        for j in range(1,k+1):
            X=E[k-j];Y=P[j];sign=1 if j&1 else -1
            if not integral:sign*=L**(j-1)*factorial(k-1)//factorial(k-j)
            for i,v in enumerate(X):
                if v:
                    q=v*sign
                    for b in range(d+1-i):
                        if Y[b]:a[i+b]+=q*Y[b]
        if integral:
            assert all(v%k==0 for v in a),(r,c,k,a)
            a=[v//k for v in a]
        E.append(a);cnt+=sum(v!=0 for v in a)
        if k==r:top=a[:]
        if k>r and any(a):
            first=next(i for i,v in enumerate(a)if v)
            w=a[first] if integral else Fraction(a[first],L**k*factorial(k))
            return False,[k,first,str(w)],cnt,top
    if r==0:top=E[0]
    return True,None,cnt,top
