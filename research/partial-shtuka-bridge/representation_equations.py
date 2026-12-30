"""Exact GF(2) representation bridge; restricted toy model, not Langlands reciprocity."""
from itertools import product
from random import Random
def mul(a,b):
    return tuple(sum((a[i][k]*b[k][j] for k in range(len(b))),0)%2 for i in range(len(a)) for j in range(len(b[0])))
def matmul(a,b):
    v=mul(a,b); n=len(b[0])
    return tuple(v[i:i+n] for i in range(0,len(v),n))
def eye(n):
    return tuple(tuple(int(i==j) for j in range(n)) for i in range(n))
def inverse(a):
    n=len(a); r=[list(x+y) for x,y in zip(a,eye(n))]
    for i in range(n):
        k=next((k for k in range(i,n) if r[k][i]),None)
        if k is None: raise ValueError("singular")
        r[i],r[k]=r[k],r[i]
        for j in range(n):
            if j!=i and r[j][i]: r[j]=[x^y for x,y in zip(r[j],r[i])]
    return tuple(tuple(x[n:]) for x in r)
def conjugate(a,p):
    return matmul(matmul(inverse(p),a),p)
def tensor(a,b):
    return tuple(tuple(x*y for x in ar for y in br) for ar in a for br in b)
def xor_cost(a):
    return sum(max(0,sum(row)-1) for row in a)
def benchmark():
    rng=Random(42); n=3; I=eye(n)
    bases=[]
    for bits in product(range(2),repeat=n*n):
        p=tuple(bits[i:i+n] for i in range(0,n*n,n))
        try: q=inverse(p)
        except ValueError: continue
        bases.append((p,q))
    before=after=0
    for _ in range(100):
        a=tuple(tuple(rng.randrange(2) for _ in range(n)) for _ in range(n))
        # Include both conversion costs: conservative linear XOR proxy only.
        cost,p,b=min((xor_cost(q)+xor_cost(matmul(matmul(q,a),p))+xor_cost(p),p,matmul(matmul(q,a),p)) for p,q in bases)
        assert matmul(matmul(p,b),inverse(p))==a
        assert conjugate(tensor(a,a),tensor(p,p))==tensor(b,b)
        assert cost<=xor_cost(a)
        before+=xor_cost(a);after+=cost
    return dict(cases=100,bases=len(bases),baseline_xor_proxy=before,optimized_xor_proxy=after)
if __name__=="__main__":
    print(benchmark())
