"""Exact binary extension field semilinear covariance experiment."""
import random
def mul(a,b,m,p):
    c=0
    while b:
        if b&1:c^=a
        b>>=1;a<<=1
        if a>>m:a^=p
    return c
def power(a,k,m,p):
    r=1
    while k:
        if k&1:r=mul(r,a,m,p)
        a=mul(a,a,m,p);k>>=1
    return r
def mm(a,b,m,p):
    return tuple(tuple(mul(a[i][0],b[0][j],m,p)^mul(a[i][1],b[1][j],m,p) for j in range(2)) for i in range(2))
def frob(a,m,p):
    return tuple(tuple(mul(x,x,m,p) for x in row) for row in a)
def inv(a,m,p):
    d=mul(a[0][0],a[1][1],m,p)^mul(a[0][1],a[1][0],m,p)
    if not d:raise ValueError("singular")
    k=power(d,(1<<m)-2,m,p)
    return tuple(tuple(mul(x,k,m,p) for x in row) for row in ((a[1][1],a[0][1]),(a[1][0],a[0][0])))
def monodromy(a,m,p):
    r=((1,0),(0,1))
    for _ in range(m):
        r=mm(r,a,m,p);a=frob(a,m,p)
    return r
def benchmark():
    rng=random.Random(42);out={}
    for m,p in [(12,0x1053),(24,0x100001b)]:
        n=0
        for _ in range(100):
            a=tuple(tuple(rng.randrange(1<<m) for _ in range(2)) for _ in range(2))
            x=rng.randrange(1<<m);b=((1,x),(0,1));q=inv(b,m,p)
            c=mm(mm(q,a,m,p),frob(b,m,p),m,p)
            assert monodromy(c,m,p)==mm(mm(q,monodromy(a,m,p),m,p),b,m,p)
            n+=1
        out[m]=n
    return out
if __name__=="__main__":print(benchmark())
