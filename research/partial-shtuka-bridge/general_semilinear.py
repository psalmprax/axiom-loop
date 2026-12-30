"""General binary extension-field matrix operations and semilinear descent."""
from semilinear_equations import mul, power
from functools import reduce
from operator import xor
from random import Random

def eye(n):return tuple(tuple(int(i==j) for j in range(n)) for i in range(n))
def mm(a,b,m,p):
    return tuple(tuple(reduce(xor,(mul(x,y,m,p) for x,y in zip(row,col)),0) for col in zip(*b)) for row in a)
def frob(a,m,p):return tuple(tuple(mul(x,x,m,p) for x in row) for row in a)
def solve(a,b,m,p):
    n=len(a[0]);r=[list(x)+list(y) for x,y in zip(a,b)];k=0
    for j in range(n):
        i=next((i for i in range(k,len(r)) if r[i][j]),None)
        if i is None:continue
        r[k],r[i]=r[i],r[k]
        d=power(r[k][j],(1<<m)-2,m,p)
        r[k]=[mul(x,d,m,p) for x in r[k]]
        for i in range(len(r)):
            if i!=k and r[i][j]:
                d=r[i][j];r[i]=[x^mul(d,y,m,p) for x,y in zip(r[i],r[k])]
        k+=1
    if any(not any(x[:n]) and any(x[n:]) for x in r):raise ValueError("inconsistent")
    if k!=n:raise ValueError("underdetermined")
    return tuple(tuple(x[n:]) for x in r[:n])
def monodromy(a,m,p):
    r=eye(len(a))
    for _ in range(m):r=mm(r,a,m,p);a=frob(a,m,p)
    return r
def benchmark():
    rng=Random(42);count=0
    for m,p in ((3,11),(12,0x1053),(24,0x100001b)):
        for n in (2,3,4):
            for _ in range(5):
                a=tuple(tuple(rng.randrange(1<<m) for j in range(n)) for i in range(n))
                b=tuple(tuple(int(i==j) if i>=j else rng.randrange(1<<m) for j in range(n)) for i in range(n))
                q=solve(b,eye(n),m,p)
                c=mm(mm(q,a,m,p),frob(b,m,p),m,p)
                assert monodromy(c,m,p)==mm(mm(q,monodromy(a,m,p),m,p),b,m,p)
                assert solve(b,mm(b,a,m,p),m,p)==a
                count+=1
    return {"covariance":count,"reconstruction":count}
if __name__=="__main__":print(benchmark())
