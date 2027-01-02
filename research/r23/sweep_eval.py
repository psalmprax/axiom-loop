"""Compare the R25 and R26 engines on identical logical maps."""
from random import Random
from time import perf_counter
from route_eval import check, circuit, matrix, compile_connected, synth_cnot_depth_line_kms, np
from sweep import compile_sweep, line_portfolio


def panel(kind,n,step):
    edges = {(i,i+1) for i in range(n-1) if kind!='grid' or (i+1)%step}
    if kind=='grid':
        edges.update((i,i+step) for i in range(n-step))
    if kind=='ring':
        edges.add((0,n-1))
    edges |= {(b,a) for a,b in edges}
    ids = list(range(n))
    methods = ['r25','count','depth']
    if kind=='line':
        methods.extend(['kms','portfolio'])
    totals = {m:[0,0,0.] for m in methods}
    for seed in range(262000,262012):
        rng = Random(seed)
        source = [tuple(rng.sample(ids,2)) for _ in range(4*n*n)]
        scores = {}
        for method in methods:
            start = perf_counter()
            if method=='r25':
                q = circuit(n,compile_connected(n,source,edges))
            elif method=='portfolio':
                q = circuit(n,line_portfolio(n,source))
            elif method=='kms':
                mat = np.array([[bool(v & (1<<i)) for i in ids] for v in matrix(n,source)])
                q = synth_cnot_depth_line_kms(mat)
            else:
                q = circuit(n,compile_sweep(n,source,edges,method))
            elapsed = perf_counter()-start
            count,depth = check(q,source,edges,ids)
            scores[method] = count,depth
            totals[method][0] += count
            totals[method][1] += depth
            totals[method][2] += elapsed
        if kind=='line' and scores['portfolio'][1]>scores['kms'][1]:
            raise ArithmeticError('line depth')
        if scores['count']>scores['r25'] or scores['depth'][1]>scores['count'][1]:
            raise ArithmeticError((kind,n,seed))
    print(kind,n,totals,flush=True)


if __name__=='__main__':
    for width,columns in [(6,3),(12,4),(16,4)]:
        for topology in ('line','ring','grid'):
            panel(topology,width,columns)
