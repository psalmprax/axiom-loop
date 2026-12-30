"""Exact GF(2) reversible linear synthesis, with executable exhaustive verification."""
from representation_equations import eye, inverse
from itertools import product

def synthesize(a):
    inverse(a)
    n=len(a)
    r=[list(row) for row in a]
    gates=[]
    def add(c,t):
        r[t]=[x^y for x,y in zip(r[t],r[c])]
        gates.append((c,t))
    for j in range(n):
        k=next(k for k in range(j,n) if r[k][j])
        if k!=j:
            add(k,j);add(j,k);add(k,j)
        for k in range(n):
            if k!=j and r[k][j]:add(j,k)
    assert tuple(map(tuple,r))==eye(n)
    return tuple(reversed(gates))

def execute(gates,x):
    x=list(x)
    for c,t in gates:x[t]^=x[c]
    return tuple(x)

def benchmark():
    n=3; matrices=checks=cnots=0
    for bits in product(range(2),repeat=n*n):
        a=tuple(bits[i:i+n] for i in range(0,n*n,n))
        try:g=synthesize(a)
        except ValueError:continue
        matrices+=1;cnots+=len(g)
        for x in product(range(2),repeat=n):
            assert execute(g,x)==tuple(sum(i*j for i,j in zip(r,x))%2 for r in a)
            checks+=1
    return dict(matrices=matrices,truth_table_checks=checks,cnots=cnots,toffoli=0)
if __name__=="__main__":print(benchmark())
