"""Exact shortest CNOT synthesis on GL(3,2), all-to-all connectivity."""
from collections import deque
from itertools import product
from reversible_linear import synthesize, execute
from representation_equations import eye

def shortest_paths():
    root=eye(3)
    paths={root:()}
    q=deque([root])
    while q:
        a=q.popleft()
        for c in range(3):
            for t in range(3):
                if c==t:continue
                b=list(a)
                b[t]=tuple(x^y for x,y in zip(a[t],a[c]))
                b=tuple(b)
                if b not in paths:
                    paths[b]=paths[a]+((c,t),)
                    q.append(b)
    return paths

def benchmark():
    paths=shortest_paths()
    assert len(paths)==168
    base=opt=checks=improved=0
    for a,g in paths.items():
        old=synthesize(a)
        assert len(g)<=len(old)
        base+=len(old);opt+=len(g);improved+=len(g)<len(old)
        for x in product(range(2),repeat=3):
            expected=tuple(sum(i*j for i,j in zip(r,x))%2 for r in a)
            assert execute(g,x)==execute(old,x)==expected
            checks+=1
    return dict(matrices=len(paths),baseline_cnots=base,optimal_cnots=opt,
                improved=improved,truth_table_checks=checks)
if __name__=="__main__":print(benchmark())
