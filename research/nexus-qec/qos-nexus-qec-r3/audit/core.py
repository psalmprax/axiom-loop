"""Independent integer-only checks for binary CSS/BCH destructive-endpoint bounds.

No producer routines imported. Public values and probability units remain exact
Fractions. This module does not claim live memory or circuit-level error rates.
"""
from fractions import Fraction
from math import comb, prod
import hashlib, json
from functools import lru_cache
from pathlib import Path

TARGET=Fraction(1,10**13)
BASELINE_PHYSICAL=88489917
NLOGICAL=10_000_000
PS=Fraction(1,1000)
WINDOWS=14
P=(1-(1-2*PS)**WINDOWS)/2

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def frac(v):
    if isinstance(v,bool) or isinstance(v,float): raise TypeError("probabilities require exact data")
    if isinstance(v,dict):
        if set(v)!= {'numerator','denominator'}: raise ValueError("fraction schema")
        return Fraction(int(v['numerator']),int(v['denominator']))
    return Fraction(v)

def out(x, scale):
    x=frac(x)
    return Fraction(-(-x.numerator * scale//x.denominator),scale)

@lru_cache(maxsize=16384)
def tail(n,t,q,scale=10**100):
    """Exact upward-rounded binomial tail each level, via integer numerator."""
    if type(n)!=int or type(t)!=int or not 1<=n or not 0<=t<n: raise ValueError("invalid n,t")
    q=frac(q)
    if not 0<=q<=1: raise ValueError("invalid q")
    a,b=q.numerator,q.denominator
    if a==0: return Fraction(0)
    if a==b: return Fraction(1)
    c=b-a
    # Compute terms through the complement, exact integer arithmetic.
    term=c**n; s=term
    for j in range(1,t+1):
        term=term*(n-j+1)*a//(j*c)
        s+=term
    d=b**n
    return out(Fraction(d-s,d),scale)

def rank(rows):
    basis={}
    for x in rows:
        if type(x)!=int or x<0: raise ValueError("invalid row")
        while x:
            i=x.bit_length()-1
            if i in basis: x^=basis[i]
            else: basis[i]=x; break
    return basis

def reduce(x,basis):
    for i in sorted(basis,reverse=True):
        if x>>i&1: x^=basis[i]
    return x

def dot(a,b): return (a&b).bit_count()&1

def css(n,hx,hz,lx,lz):
    if type(n)!=int or n<=0: raise ValueError("invalid n")
    for rows in hx,hz,lx,lz:
        if any(type(x)!=int or not 0<=x<1<<n for x in rows): raise ValueError("row outside code")
    rx,rz=len(rank(hx)),len(rank(hz))
    k=n-rx-rz
    if k<0 or len(lx)!=k or len(lz)!=k: raise ValueError("dimension")
    if any(dot(a,b) for a in hx for b in hz): raise ValueError("stabilizer anticommute")
    if any(dot(a,b) for a in lx for b in hz): raise ValueError("logical X anticommutes")
    if any(dot(a,b) for a in lz for b in hx): raise ValueError("logical Z anticommutes")
    if any(dot(a,b)!=(i==j) for i,a in enumerate(lx) for j,b in enumerate(lz)): raise ValueError("logical dual pairing")
    return {'n':n,'k':k,'rank_x':rx,'rank_z':rz,'logical_pairs':k*k}

def mul(a,b,poly):
    m=poly.bit_length()-1; res=0
    if not m or not poly&1 or min(a,b)<0 or max(a,b)>=1<<m: raise ValueError("invalid field")
    while b:
        if b&1: res^=a
        a<<=1
        if a>>m: a^=poly
        b>>=1
    return res

def bch_distance(n,t,poly,alpha,h,*,first=1):
    """Prove d>=2t+1 from distinct nonzero evaluation points and consecutive roots.

    Need n distinct powers of alpha in GF(2^m), where alpha^n=1. Irreducibility
    verified by primitive x cycle or by checking invertibility via field test.
    For general binary polynomials, gcd(x^(2^i)-x, poly)=1 (i<=m/2) and final
    Frobenius identity. This also handles nonprimitive n dividing field order.
    """
    m=poly.bit_length()-1
    if m<1 or type(n)!=int or n>2**m-1 or not 0<=2*t<n: raise ValueError("code length/dist")
    def rem(a,b):
        while a and a.bit_length()>=b.bit_length(): a^=b<<(a.bit_length()-b.bit_length())
        return a
    def gcd(a,b):
        while b: a,b=b,rem(a,b)
        return a
    x=rem(2,poly); z=x
    for j in range(1,m+1):
        z=mul(z,z,poly)
        if j<=m//2 and gcd(z^x,poly)!=1: raise ValueError("field modulus reducible")
    if z!=x: raise ValueError("field Frobenius")
    points=[1]
    for _ in range(1,n): points.append(mul(points[-1],alpha,poly))
    if len(set(points))!=n or 0 in points or mul(points[-1],alpha,poly)!=1: raise ValueError("root order")
    basis=rank(h)
    def power(a,e):
        if e<0: raise ValueError("negative root exponent")
        b=1
        while e:
            if e&1: b=mul(b,a,poly)
            a=mul(a,a,poly); e>>=1
        return b
    for j in range(first,first+2*t):
        vals=[power(x,j%n) for x in points]
        for i in range(m):
            row=sum(((v>>i)&1)<<k for k,v in enumerate(vals))
            if reduce(row,basis): raise ValueError(f"missing root coordinate {j},{i}")
    return {'nonzero_distinct_points':n,'field_degree':m,'first_root':first,'consecutive_roots':2*t,'designed_distance_lower':2*t+1}

def tile(ns,ks,ts,scale=10**100,p=P):
    if not(len(ns)==len(ks)==len(ts)>0) or any(type(n)!=int or type(k)!=int or not 1<=k<=n for n,k in zip(ns,ks)): raise ValueError("tile schema")
    q=frac(p); stages=[]
    for n,t in zip(ns,ts):
        q=tail(n,t,q,scale)
        stages.append(q)
    n,k=prod(ns),prod(ks)
    return {'data':n,'capacity':k,'ancillas':n-k,'physical':2*n-k,'q':q,'stages':stages}

def aggregate(tiles,target=NLOGICAL):
    """No iid assumption across output lanes; use union bound of used lanes."""
    physical=capacity=used=0; joint=Fraction(0)
    for t,count,u in tiles:
        if type(count)!=int or count<=0 or type(u)!=int or not 0<=u<=t['capacity']*count: raise ValueError("invalid allocation")
        capacity+=t['capacity']*count; used+=u; physical+=t['physical']*count
        joint+=2*u*t['q']
    if used!=target: raise ValueError("target shortfall/overcount")
    return {'capacity':capacity,'padding':capacity-used,'modeled_physical':physical,'joint_upper':min(1,joint)}

def enc(v):
    if isinstance(v,Fraction): return {'numerator':str(v.numerator),'denominator':str(v.denominator),'decimal_approx':format(float(v),'.17g')}
    if isinstance(v,list): return [enc(a) for a in v]
    if isinstance(v,dict): return {k:enc(x) for k,x in v.items()}
    return v
