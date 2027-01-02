from random import Random
from sweep import compile_sweep as compile_connected
from connected import depth, verify
from portfolio import shortest

for n in (2,3):
    for ops in shortest(n).values():
        edges = [(i,i+1) for i in range(n-1)]
        out = compile_connected(n,ops,edges)
        assert verify(n,out)==verify(n,ops)
        assert all(abs(a-b)==1 for a,b in out)

rng = Random(251)
for n in (4,5,8,12,16,24,32,64):
    edges = [(i,rng.randrange(i)) for i in range(1,n)]
    ops = [tuple(rng.sample(range(n),2)) for _ in range(3*n)]
    small = compile_connected(n,iter(ops),iter(edges))
    shallow = compile_connected(n,ops,edges,'depth')
    assert len(small)<=len(shallow)
    assert depth(n,shallow)<=depth(n,small)
    for result in (small,shallow):
        assert verify(n,result)==verify(n,ops)
        assert all((a,b) in edges or (b,a) in edges for a,b in result)
for bad in ([],[(0,1)],[(0,1),(2,2)],[(0,1),(1,3)]):
    try:
        compile_connected(3,[],bad)
    except ValueError:
        continue
    raise AssertionError(bad)
print('Connected synthesis checks passed')
