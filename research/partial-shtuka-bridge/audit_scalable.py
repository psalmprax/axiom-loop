"""Reproducible scalable synthesis audit; verifies every candidate."""
from random import Random
from representation_equations import eye
from reversible_linear import synthesize, execute

def audit():
    rng=Random(42)
    out={}
    for n in (12,24,64):
        base=best=checks=0
        for _ in range(20):
            a=list(map(list,eye(n)))
            for k in range(n*n):
                c,t=rng.sample(range(n),2)
                a[t]=[x^y for x,y in zip(a[t],a[c])]
            a=tuple(map(tuple,a))
            g=synthesize(a)
            candidates=[g,tuple((t,c) for c,t in reversed(synthesize(tuple(zip(*a)))))]
            for order in (tuple(reversed(range(n))),tuple(sorted(range(n),key=lambda i:sum(a[i])))):
                b=tuple(tuple(a[i][j] for j in order) for i in order)
                candidates.append(tuple((order[c],order[t]) for c,t in synthesize(b)))
            for circuit in candidates:
                for j,x in enumerate(eye(n)):
                    if execute(circuit,x)!=tuple(row[j] for row in a):
                        raise AssertionError((n,j))
                    checks+=1
            base+=len(g)
            best+=min(map(len,candidates))
        out[n]=dict(baseline=base,optimized=best,checks=checks)
    return out
if __name__=="__main__":print(audit())
