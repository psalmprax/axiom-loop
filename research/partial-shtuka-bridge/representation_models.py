"""Exact bounded models, not proofs of general correspondences."""
from itertools import product
from arithmetic_models import matmul, matinv, identity, tensor, frobenius


def rank(F, matrix):
    a=[list(r) for r in matrix]
    if not a:
        return 0
    k=0
    minus=(F.p-1,)+(0,)*(F.n-1)
    for j in range(len(a[0])):
        i=next((i for i in range(k,len(a)) if a[i][j]!=F.zero),None)
        if i is None:
            continue
        a[k],a[i]=a[i],a[k]
        s=F.inverse(a[k][j])
        a[k]=[F.mul(s,x) for x in a[k]]
        for i in range(k+1,len(a)):
            c=F.mul(minus,a[i][j])
            a[i]=[F.add(x,F.mul(c,y)) for x,y in zip(a[i],a[k])]
        k+=1
    return k


def exhaustive_intertwiners(F, left, right, budget=100000):
    """Enumerate Hom between two generator representations."""
    if not left or len(left)!=len(right):
        raise ValueError("matching nonempty generator lists required")
    m,n=len(right[0]),len(left[0])
    if F.q**(m*n)>budget:
        raise ValueError("enumeration budget")
    elems=tuple(product(range(F.p),repeat=F.n))
    for flat in product(elems,repeat=m*n):
        x=tuple(tuple(flat[i*n:(i+1)*n]) for i in range(m))
        if all(matmul(F,x,a)==matmul(F,b,x) for a,b in zip(left,right)):
            yield x


def weil_deligne_check(F, phi, N, q):
    """Check nilpotence and Phi N Phi^-1 = q^-1 N in a coefficient field."""
    n=len(phi)
    scalar=(q%F.p,)+(0,)*(F.n-1)
    if scalar==F.zero:
        raise ValueError("residue characteristic must differ from coefficient characteristic")
    power=identity(F,n)
    for _ in range(n):
        power=matmul(F,power,N)
    zero=tuple((F.zero,)*n for _ in range(n))
    rhs=tuple(tuple(F.mul(F.inverse(scalar),x) for x in r) for r in N)
    return power==zero and matmul(F,matmul(F,phi,N),matinv(F,phi))==rhs


def descent_check(F, A):
    """Cyclic finite-field semilinear descent cocycle."""
    a=identity(F,len(A))
    b=A
    for _ in range(F.n):
        a=matmul(F,a,b)
        b=frobenius(F,b)
    return a==identity(F,len(A))


def cohomology_dimension(F, incoming, outgoing):
    """Dimension ker(d_next)/im(d_prev) for a finite complex."""
    if matmul(F,outgoing,incoming)!=tuple(tuple(F.zero for _ in incoming[0]) for _ in outgoing):
        raise ValueError("not a chain complex")
    return len(incoming)-rank(F,incoming)-rank(F,outgoing)


def tensor_transfer(F,left,right):
    if len(left)!=len(right):
        raise ValueError("generator mismatch")
    return tuple(tensor(F,a,b) for a,b in zip(left,right))


def intertwiners(F, left, right, budget=100000):
    """Enumerate the exact Hom space, bounding output rather than ambient search."""
    from linear_discovery import hom_basis
    basis=hom_basis(F,left,right)
    m,n=len(right[0]),len(left[0])
    if F.q**len(basis)>budget:
        raise ValueError("Hom output budget")
    if not basis:
        yield tuple((F.zero,)*n for _ in range(m))
        return
    elems=tuple(product(range(F.p),repeat=F.n))
    for coefficients in product(elems,repeat=len(basis)):
        x=[[F.zero]*n for _ in range(m)]
        for c,B in zip(coefficients,basis):
            for i in range(m):
                for j in range(n):
                    x[i][j]=F.add(x[i][j],F.mul(c,B[i][j]))
        yield tuple(tuple(row) for row in x)
