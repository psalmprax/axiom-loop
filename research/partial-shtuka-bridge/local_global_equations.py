"""Finite-field local-to-global reconstruction and commuting operator checks.
Toy algebraic models, not a proof of Langlands reciprocity.
"""
from itertools import product
from representation_equations import matmul, eye, inverse

def reconstruct(rows, values, n):
    """Solve binary local constraints; reject inconsistent or nonunique data."""
    if len(rows)!=len(values) or any(len(r)!=n for r in rows):
        raise ValueError("shape mismatch")
    a=[list(r)+[v] for r,v in zip(rows,values)]
    pivots=[]
    for j in range(n):
        k=next((k for k in range(len(pivots),len(a)) if a[k][j]),None)
        if k is None: continue
        i=len(pivots)
        a[i],a[k]=a[k],a[i]
        for k in range(len(a)):
            if k!=i and a[k][j]: a[k]=[x^y for x,y in zip(a[k],a[i])]
        pivots.append(j)
    if any(not any(r[:-1]) and r[-1] for r in a): raise ValueError("inconsistent")
    if len(pivots)!=n: raise ValueError("underdetermined")
    return tuple(a[i][-1] for i in range(n))

def operator_compatible(a,b,p):
    """Check exact intertwining, a necessary representation compatibility test."""
    inverse(p)
    return matmul(a,p)==matmul(p,b)

def commuting_family(operators):
    return all(matmul(a,b)==matmul(b,a) for a in operators for b in operators)

def benchmark():
    rows=((1,1,0),(0,1,1),(1,1,1),(1,0,1))
    for x in product(range(2),repeat=3):
        values=tuple(sum(a*b for a,b in zip(r,x))%2 for r in rows)
        assert reconstruct(rows,values,3)==x
    for r,v in [(((1,0,0),),(1,)),(((1,0,0),(1,0,0)),(0,1))]:
        try: reconstruct(r,v,3)
        except ValueError: pass
        else: raise AssertionError("invalid local data accepted")
    a=((0,1),(1,0))
    assert commuting_family([eye(2),a])
    assert not commuting_family([a,((1,1),(0,1))])
    assert operator_compatible(a,a,eye(2))
    return {"reconstruction_cases":8,"negative_cases":2,"operator_checks":3}

if __name__=="__main__":
    print(benchmark())
