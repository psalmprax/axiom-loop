"""Finite exact models motivated by three Constantterm/gln challenge clauses.

These models deliberately do not identify their categories with those in Challenge.lean.
"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from math import comb, factorial
import random


@dataclass(frozen=True)
class Quadratic:
    """Unramified quadratic Z/p^n-algebra, root x of x² + t*x + u."""
    p: int
    n: int
    t: int
    u: int

    def __post_init__(self):
        if type(self.p) is not int or self.p < 2 or any(self.p % d == 0 for d in range(2, int(self.p**.5)+1)):
            raise ValueError("prime required")
        if type(self.n) is not int or self.n < 1:
            raise ValueError("positive integral precision required")
        if any((x*x+self.t*x+self.u)%self.p == 0 for x in range(self.p)):
            raise ValueError("quadratic must be irreducible modulo p")

    @property
    def m(self): return self.p**self.n
    @property
    def zero(self): return (0,0)
    @property
    def one(self): return (1,0)

    def e(self,a,b=0): return (a%self.m,b%self.m)
    def add(self,a,b): return self.e(a[0]+b[0],a[1]+b[1])
    def neg(self,a): return self.e(-a[0],-a[1])
    def sub(self,a,b): return self.add(a,self.neg(b))
    def mul(self,a,b): return self.e(a[0]*b[0]-self.u*a[1]*b[1],a[0]*b[1]+a[1]*b[0]-self.t*a[1]*b[1])
    def sigma(self,a): return self.e(a[0]-self.t*a[1],-a[1])
    def unit(self,a): return any(c%self.p for c in a)
    def inv(self,a):
        if not self.unit(a): raise ValueError("nonunit")
        b=self.sigma(a)
        norm=self.mul(a,b)
        assert norm[1]==0
        return self.mul(b,self.e(pow(norm[0],-1,self.m)))
    def power(self,a,k):
        if k<0: return self.power(self.inv(a),-k)
        out=self.one
        while k:
            if k&1: out=self.mul(out,a)
            a=self.mul(a,a);k//=2
        return out
    def reduce(self,n): return Quadratic(self.p,n,self.t,self.u)


def eye(R,n):return tuple(tuple(R.e(int(i==j)) for j in range(n)) for i in range(n))
def mm(R,A,B):
    return tuple(tuple(sum_e(R,(R.mul(x,y) for x,y in zip(row,col))) for col in zip(*B)) for row in A)
def sum_e(R,items):
    out=R.zero
    for x in items:out=R.add(out,x)
    return out
def sig(R,A):return tuple(tuple(R.sigma(x) for x in row) for row in A)
def ma(R,A,B):return tuple(tuple(R.add(x,y) for x,y in zip(ar,br)) for ar,br in zip(A,B))
def invmat(R,A):
    n=len(A)
    if n==0 or any(len(row)!=n for row in A):raise ValueError("square matrix required")
    T=[list(a)+list(b) for a,b in zip(A,eye(R,n))]
    for j in range(n):
        k=next((k for k in range(j,n) if R.unit(T[k][j])),None)
        if k is None:raise ValueError("matrix noninvertible")
        T[j],T[k]=T[k],T[j]
        a=R.inv(T[j][j]);T[j]=[R.mul(a,t) for t in T[j]]
        for k in range(n):
            if k==j:continue
            a=T[k][j];T[k]=[R.sub(t,R.mul(a,s)) for t,s in zip(T[k],T[j])]
    return tuple(tuple(r[n:]) for r in T)


def matvec(R,A,v):return tuple(row[0] for row in mm(R,A,tuple((x,) for x in v)))

def lang_gauge(R,A):
    """Solve A = G sigma(G)^(-1) over a finite unramified local ring.

    Construct fixed columns by trace descent, with no division by 2.
    If A sigma(A)=I, v + A sigma(v) is fixed.  Each basis vector lies
    in the R-span of fixed columns from v=e_i and v=x e_i because the
    determinant of their scalar coefficient system is sigma(x)-x, a unit.
    Nakayama gives n independent columns mod p, hence an invertible G.
    """
    n=len(A)
    if n==0 or any(len(row)!=n for row in A):raise ValueError("invalid shape")
    if mm(R,A,sig(R,A))!=eye(R,n):raise ValueError("cocycle obstruction")
    cand=[]
    for j in range(n):
        for scalar in (R.one,R.e(0,1)):
            v=tuple(scalar if i==j else R.zero for i in range(n))
            fs=matvec(R,A,tuple(R.sigma(x) for x in v))
            cand.append(tuple(R.add(x,y) for x,y in zip(v,fs)))
    # Greedy column independence over residue field using row echelon.
    F=R.reduce(1);basis=[];cols=[]
    for c in cand:
        w=[F.e(*x) for x in c]
        for j,r in basis:
            t=w[j]
            w=[F.sub(x,F.mul(t,y)) for x,y in zip(w,r)]
        j=next((i for i,x in enumerate(w) if x!=F.zero),None)
        if j is None:continue
        w=[F.mul(F.inv(w[j]),x) for x in w]
        basis.append((j,w));cols.append(c)
        if len(cols)==n:break
    if len(cols)!=n:raise ArithmeticError("fixed columns do not span")
    G=tuple(zip(*cols))
    if mm(R,A,sig(R,G))!=G or mm(R,G,invmat(R,sig(R,G)))!=A:
        raise ArithmeticError("gauge replay")
    return G


def tensor(R,A,B):
    return tuple(tuple(R.mul(A[i][j],B[k][l]) for j in range(len(A[0])) for l in range(len(B[0]))) for i in range(len(A)) for k in range(len(B)))


def curve_count(R,a,b):
    """Actual finite-field E:y²=x³+ax+b affine point enumeration + infinity."""
    if R.n!=1: raise ValueError("field required")
    if R.p<=3 or (4*a**3+27*b*b)%R.p==0: raise ValueError("smooth short Weierstrass curve required")
    elems=[R.e(x,y) for x in range(R.p) for y in range(R.p)]
    counts={}
    for y in elems:
        yy=R.mul(y,y);counts[yy]=counts.get(yy,0)+1
    total=1
    for x in elems:
        rhs=R.add(R.add(R.power(x,3),R.mul(R.e(a),x)),R.e(b))
        total+=counts.get(rhs,0)
    return total


def curve_prime_count(p,a,b):
    if p<=3 or (4*a**3+27*b*b)%p==0:raise ValueError("smooth short Weierstrass curve required")
    return 1+sum(sum((y*y-x**3-a*x-b)%p==0 for y in range(p)) for x in range(p))


def zeta_recurrence(p,n1,m):
    """Reciprocal-root power sum of U² - aU + p, a=p+1-#E(Fp)."""
    a=p+1-n1
    if a*a>4*p:raise ValueError("Hasse bound violation")
    v,w=2,a
    for _ in range(m):v,w=w,a*w-p*v
    return p**m+1-v


def pd_mul(A,B):
    """DP polynomial basis e_i=x^i/i!, integer coordinates."""
    out=[0]*(len(A)+len(B)-1)
    for i,a in enumerate(A):
        for j,b in enumerate(B):out[i+j]+=a*b*comb(i+j,i)
    return tuple(out)


def pd_gamma(A,n):
    """Exact divided powers; integral DP coordinates must persist.
    A has zero constant term (augmentation ideal).
    """
    if n<0 or not A or A[0]!=0:raise ValueError("PD ideal required")
    out=(1,)
    for _ in range(n):out=pd_mul(out,A)
    den=factorial(n)
    if any(v%den for v in out):raise ArithmeticError("PD integrality")
    return tuple(v//den for v in out)


def polytrim(A):
    a=list(A)
    while len(a)>1 and a[-1]==0:a.pop()
    return tuple(a)


def pd_eval(A):
    """Independent ordinary rational polynomial representation."""
    return polytrim(tuple(Fraction(v,factorial(i)) for i,v in enumerate(A)))


def qmul(A,B):
    out=[Fraction(0)]*(len(A)+len(B)-1)
    for i,a in enumerate(A):
        for j,b in enumerate(B):out[i+j]+=a*b
    return polytrim(out)


def la_mul(A,B):
    out={}
    for (i,j),a in A.items():
        for (k,l),b in B.items():out[(i+k,j+l)]=out.get((i+k,j+l),0)+a*b
    return {k:v for k,v in out.items() if v}
def phi(A,p):
    return {k:v*Fraction(p)**(k[0]+k[1]) for k,v in A.items() if v}
def mono(A):
    return {(i,j-1):v*j for (i,j),v in A.items() if j and v}
def anti(A):
    return {(i,j+1):Fraction(v,j+1) for (i,j),v in A.items() if v}
def scale(A,c):return {k:v*c for k,v in A.items() if v*c}
def act(A,a,b):
    """Affine action t -> a*t, L -> L + b*t; commutes with phi and N."""
    if not a:raise ValueError("invertible action required")
    out={}
    for (i,j),v in A.items():
        for k in range(j+1):
            key=(i+k,j-k);out[key]=out.get(key,0)+v*Fraction(a)**i*comb(j,k)*Fraction(b)**k
    return {k:v for k,v in out.items() if v}


def curve_points(R,a,b):
    if R.n!=1 or R.p<=3 or (4*a**3+27*b*b)%R.p==0:
        raise ValueError("smooth short Weierstrass over a field required")
    elems=[R.e(x,y) for x in range(R.p) for y in range(R.p)]
    ys={}
    for y in elems:ys.setdefault(R.mul(y,y),[]).append(y)
    return (None,)+tuple((x,y) for x in elems
        for y in ys.get(R.add(R.add(R.power(x,3),R.mul(R.e(a),x)),R.e(b)),[]))


def point_add(R,a,P,Q):
    if P is None:return Q
    if Q is None:return P
    x,y=P;z,w=Q
    if x==z and R.add(y,w)==R.zero:return None
    if x==z:
        s=R.mul(R.add(R.mul(R.e(3),R.mul(x,x)),R.e(a)),R.inv(R.mul(R.e(2),y)))
    else:s=R.mul(R.sub(w,y),R.inv(R.sub(z,x)))
    t=R.sub(R.sub(R.mul(s,s),x),z)
    return t,R.sub(R.mul(s,R.sub(x,t)),y)


def frob_point(R,P):
    if P is None:return P
    return tuple(R.sigma(v) for v in P)


def graph_coordinates(R,P):
    """Projective analogue of [w,xw,x²w,yw] line; infinity is not affine."""
    if P is None:raise ValueError("affine point required")
    x,y=P
    return R.one,x,R.mul(x,x),y


def recover_graph(R,a,b,v):
    """Recover a point from a nonzero generator, rejecting malformed graph."""
    if len(v)!=4 or not R.unit(v[0]):raise ValueError("invalid graph generator")
    _,x,z,y=[R.mul(t,R.inv(v[0])) for t in v]
    if z!=R.mul(x,x) or R.mul(y,y)!=R.add(R.add(R.power(x,3),R.mul(R.e(a),x)),R.e(b)):
        raise ValueError("coordinate equation failure")
    return x,y
