"""Bounded arithmetic models; no general Langlands or absolute shtuka claim."""
from itertools import product
from fractions import Fraction


def identity(F,n):
    return tuple(tuple(F.one if i==j else F.zero for j in range(n)) for i in range(n))


def total(F,values):
    a=F.zero
    for v in values:
        a=F.add(a,v)
    return a


def matmul(F,a,b):
    if not a or not b or not b[0] or any(len(row)!=len(b) for row in a) or any(len(row)!=len(b[0]) for row in b):
        raise ValueError("incompatible matrix dimensions")
    return tuple(tuple(total(F,(F.mul(x,y) for x,y in zip(row,col)))
                       for col in zip(*b)) for row in a)


def matinv(F,a):
    n=len(a)
    if not n or any(len(r)!=n for r in a):
        raise ValueError("nonempty square matrix required")
    rows=[list(r)+list(s) for r,s in zip(a,identity(F,n))]
    minus=(F.p-1,)+(0,)*(F.n-1)
    for j in range(n):
        pivot=next((i for i in range(j,n) if rows[i][j]!=F.zero),None)
        if pivot is None:
            raise ValueError("singular matrix")
        rows[j],rows[pivot]=rows[pivot],rows[j]
        scale=F.inverse(rows[j][j])
        rows[j]=[F.mul(x,scale) for x in rows[j]]
        for i in range(n):
            if i!=j:
                c=F.mul(minus,rows[i][j])
                rows[i]=[F.add(x,F.mul(c,y)) for x,y in zip(rows[i],rows[j])]
    return tuple(tuple(r[n:]) for r in rows)


def gl(F,n,budget=100000):
    if n<1 or F.q**(n*n)>budget:
        raise ValueError("enumeration budget")
    elements=tuple(product(range(F.p),repeat=F.n))
    for flat in product(elements,repeat=n*n):
        a=tuple(tuple(flat[i*n:(i+1)*n]) for i in range(n))
        try:
            matinv(F,a)
        except ValueError:
            continue
        yield a


def frobenius(F,a):
    return tuple(tuple(F.power(x,F.p) for x in r) for r in a)


def tensor(F,a,b):
    return tuple(tuple(F.mul(x,y) for x in r for y in s) for r in a for s in b)


def check_representation(F,group,multiply,rho):
    group=tuple(group)
    if not group:
        raise ValueError("empty group")
    n=len(rho(group[0]))
    for g in group:
        A=rho(g)
        if len(A)!=n:
            return False
        try:
            matinv(F,A)
        except ValueError:
            return False
    return all(rho(multiply(a,b))==matmul(F,rho(a),rho(b))
               for a in group for b in group)


def local_mul(a,b,p,k):
    """Equal-characteristic truncated power series over F_p."""
    return tuple(sum(a[j]*b[i-j] for j in range(i+1))%p for i in range(k))


def witt_prime_field_add(a,b,p,k):
    """W_k(F_p) in its canonical Z/p^k integer realization."""
    return (a+b)%(p**k)


def witt_prime_field_mul(a,b,p,k):
    return a*b%(p**k)


def euler_factor(matrix):
    """Coefficients of det(I-tA), exact rational Newton identities."""
    n=len(matrix)
    if any(len(r)!=n for r in matrix):
        raise ValueError("square matrix required")
    a=tuple(tuple(Fraction(x) for x in r) for r in matrix)
    power=tuple(tuple(Fraction(i==j) for j in range(n)) for i in range(n))
    traces=[]
    c=[Fraction(1)]
    for k in range(1,n+1):
        power=tuple(tuple(sum(x*y for x,y in zip(r,s)) for s in zip(*a)) for r in power)
        traces.append(sum(power[i][i] for i in range(n)))
        c.append(-sum(c[k-j]*traces[j-1] for j in range(1,k+1))/k)
    return tuple(c)


def dual_gl_root_datum(n):
    """GL_n is self-dual: roots and coroots exchange in Z^n."""
    roots=tuple(tuple(int(k==i)-int(k==j) for k in range(n))
                for i in range(n) for j in range(n) if i!=j)
    return {"rank":n,"roots":roots,"coroots":roots}
