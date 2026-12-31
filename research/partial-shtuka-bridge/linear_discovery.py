"""Finite representation discovery using exact linear systems."""
from itertools import product
from arithmetic_models import matmul


def neg(F,x):
    return F.mul((F.p-1,)+(0,)*(F.n-1),x)


def nullspace(F, rows, width):
    a=[list(r) for r in rows]
    if any(len(r)!=width for r in a):
        raise ValueError("invalid width")
    pivots=[]
    for j in range(width):
        k=len(pivots)
        i=next((i for i in range(k,len(a)) if a[i][j]!=F.zero),None)
        if i is None:
            continue
        a[k],a[i]=a[i],a[k]
        s=F.inverse(a[k][j])
        a[k]=[F.mul(s,x) for x in a[k]]
        for i in range(len(a)):
            if i!=k and a[i][j]!=F.zero:
                c=neg(F,a[i][j])
                a[i]=[F.add(x,F.mul(c,y)) for x,y in zip(a[i],a[k])]
        pivots.append(j)
    basis=[]
    for j in range(width):
        if j in pivots:
            continue
        v=[F.zero]*width
        v[j]=F.one
        for i,k in enumerate(pivots):
            v[k]=neg(F,a[i][j])
        basis.append(tuple(v))
    return tuple(basis)


def hom_equations(F,left,right):
    if not left or len(left)!=len(right):
        raise ValueError("matching generators required")
    n,m=len(left[0]),len(right[0])
    if not n or not m:
        raise ValueError("empty representation")
    rows=[]
    for A,B in zip(left,right):
        if len(A)!=n or any(len(r)!=n for r in A) or len(B)!=m or any(len(r)!=m for r in B):
            raise ValueError("inconsistent dimensions")
        for i in range(m):
            for j in range(n):
                row=[F.zero]*(m*n)
                for k in range(n):
                    row[i*n+k]=F.add(row[i*n+k],A[k][j])
                for k in range(m):
                    row[k*n+j]=F.add(row[k*n+j],neg(F,B[i][k]))
                rows.append(row)
    return rows


def hom_basis(F,left,right):
    rows=hom_equations(F,left,right)
    n,m=len(left[0]),len(right[0])
    result=tuple(tuple(v[i*n:(i+1)*n] for i in range(m)) for v in nullspace(F,rows,m*n))
    if not all(matmul(F,X,A)==matmul(F,B,X) for X in result for A,B in zip(left,right)):
        raise ArithmeticError("invalid Hom certificate")
    return result


def invariant_lines(F,generators,budget=100000):
    """Enumerate normalized common eigenvectors; absence only proves no invariant line."""
    if not generators:
        raise ValueError("generators required")
    n=len(generators[0])
    if F.q**n>budget:
        raise ValueError("enumeration budget")
    elems=tuple(product(range(F.p),repeat=F.n))
    for j in range(n):
        for tail in product(elems,repeat=n-j-1):
            v=(F.zero,)*j+(F.one,)+tail
            images=[tuple(r[0] for r in matmul(F,A,tuple((x,) for x in v))) for A in generators]
            if all(w==tuple(F.mul(w[j],x) for x in v) for w in images):
                yield v,tuple(w[j] for w in images)
