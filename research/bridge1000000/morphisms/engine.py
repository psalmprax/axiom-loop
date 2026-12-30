"""Arbitrary-order local λ-character criterion in multiplicative ε-coordinate, exact arithmetic."""
from fractions import Fraction as F
from math import factorial
from functools import lru_cache

@lru_cache(None)
def matrix(d):
    # k! Stirling second kind S(m,k)
    S=[[0]*(d+1) for _ in range(d+1)];S[0][0]=1
    for m in range(1,d+1):
        for k in range(1,m+1):S[m][k]=k*S[m-1][k]+S[m-1][k-1]
    return [[S[m][k]*factorial(k) for k in range(m+1)] for m in range(d+1)]
def moments(c):
    A=matrix(len(c));return [0]+[sum(A[m][k]*c[k-1] for k in range(1,m+1)) for m in range(1,len(c)+1)]
def esym(P):
    E=[1]
    for m in range(1,len(P)):
        x=sum((1 if j&1 else -1)*E[m-j]*P[j] for j in range(1,m+1))
        if isinstance(x,int):assert x%m==0;E.append(x//m)
        else:E.append(x/m)
    return E
def local(c,r):
    E=esym(moments(c))
    return r>=0 and all(x==0 for x in E[r+1:]), E
def complete(c,d):
    """Unique rational continuation from rank-r lower coefficients, r=len(c) <=d."""
    r=len(c);assert 0<=r<=d
    P=[F(x) for x in moments(c)];E=esym(P);A=matrix(d);out=[F(x) for x in c]
    for m in range(r+1,d+1):
        # Polynomial roots satisfy Newton power-sum recurrence beyond r.
        p=sum((1 if j&1 else -1)*E[j]*P[m-j] for j in range(1,r+1));P.append(F(p))
        out.append((P[m]-sum(A[m][k]*out[k-1] for k in range(1,m)))/A[m][m])
    return out
def binom(n,k):
    x=1
    for j in range(1,k+1):x=x*(n-j+1)//j
    return x
def split(roots,d):return [sum(binom(a,k) for a in roots) for k in range(1,d+1)]
def conv(a,b,d):
    return [sum(a[j]*b[k-j] for j in range(k+1)) for k in range(d+1)]
def enc(x):return str(x) if isinstance(x,F) and x.denominator!=1 else int(x)
