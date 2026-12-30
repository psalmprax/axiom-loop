"""Scalable binary synthesis with exact basis-vector certificates."""
from reversible_linear import synthesize, execute
from representation_equations import eye
from random import Random

def transpose(a): return tuple(zip(*a))
def optimize(a):
    n=len(a)
    candidates=[synthesize(a)]
    candidates.append(tuple((t,c) for c,t in reversed(synthesize(transpose(a)))))
    for order in (tuple(reversed(range(n))),tuple(sorted(range(n),key=lambda i:sum(a[i])))):
        b=tuple(tuple(a[i][j] for j in order) for i in order)
        candidates.append(tuple((order[c],order[t]) for c,t in synthesize(b)))
    g=min(candidates,key=len)
    for j,x in enumerate(eye(n)):
        if execute(g,x)!=tuple(row[j] for row in a):raise ValueError("certificate failure")
    return g

def benchmark():
    rng=Random(42);out={}
    for n in (12,24,64):
        base=opt=checks=0
        for _ in range(20):
            a=list(map(list,eye(n)))
            for k in range(n*n):
                c,t=rng.sample(range(n),2)
                a[t]=[x^y for x,y in zip(a[t],a[c])]
            a=tuple(map(tuple,a))
            base+=len(synthesize(a));opt+=len(optimize(a));checks+=n
        out[n]=dict(baseline=base,optimized=opt,basis_checks=checks)
    return out
if __name__=="__main__":print(benchmark())
