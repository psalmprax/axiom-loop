"""Exact Q(sqrt(2), i) arithmetic; no float or phase normalization."""
from dataclasses import dataclass
from fractions import Fraction as F

@dataclass(frozen=True,slots=True)
class K:
    a:F=F(0);b:F=F(0);c:F=F(0);d:F=F(0)
    def __bool__(self):return bool(self.a or self.b or self.c or self.d)
    def __add__(x,y):
        if not isinstance(y,K):y=K(F(y))
        return K(x.a+y.a,x.b+y.b,x.c+y.c,x.d+y.d)
    __radd__=__add__
    def __neg__(x):return K(-x.a,-x.b,-x.c,-x.d)
    def __sub__(x,y):return x+-y
    def __mul__(x,y):
        if not isinstance(y,K):y=K(F(y))
        if not x or not y:return ZERO
        if x==ONE:return y
        if y==ONE:return x
        a,b,c,d=x.a,x.b,x.c,x.d;e,f,g,h=y.a,y.b,y.c,y.d
        return K(a*e+2*b*f-c*g-2*d*h,a*f+b*e-c*h-d*g,a*g+2*b*h+c*e+2*d*f,a*h+b*g+c*f+d*e)
    __rmul__=__mul__
    def conj(x):return K(x.a,x.b,-x.c,-x.d)
    def sqrt_conj(x):return K(x.a,-x.b,x.c,-x.d)
    def inv(x):
        if not x:raise ZeroDivisionError
        n=x*x.conj();nn=n*n.sqrt_conj()
        assert nn.a and not(nn.b or nn.c or nn.d)
        t=x.conj()*n.sqrt_conj()
        return K(t.a/nn.a,t.b/nn.a,t.c/nn.a,t.d/nn.a)
    def __truediv__(x,y):return x*y.inv()
    def abs2(x):return x*x.conj()
    def wire(x):return tuple(str(v) for v in (x.a,x.b,x.c,x.d))

ZERO=K();ONE=K(F(1));I=K(c=F(1));SQ2=K(b=F(1));R=K(b=F(1,2));T=K(b=F(1,2),d=F(1,2))

def dot(a,b):return sum((x*y for x,y in zip(a,b,strict=True)),ZERO)
def matvec(v,M):return tuple(dot(v,col) for col in zip(*M))
def matrix_mul(A,B):return tuple(matvec(row,B) for row in A)
def identity(n):return tuple(tuple(ONE if i==j else ZERO for j in range(n)) for i in range(n))
def invert(A):
    n=len(A)
    if not n:return ()
    a=[list(row)+list(i) for row,i in zip(A,identity(n),strict=True)]
    for j in range(n):
        k=next((k for k in range(j,n) if a[k][j]),None)
        if k is None:raise ValueError("singular")
        a[j],a[k]=a[k],a[j];v=a[j][j].inv();a[j]=[x*v for x in a[j]]
        for k in range(n):
            if k!=j and a[k][j]:
                x=a[k][j];a[k]=[p-x*q for p,q in zip(a[k],a[j],strict=True)]
    return tuple(tuple(r[n:]) for r in a)
