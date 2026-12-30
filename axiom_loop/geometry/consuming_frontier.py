"""Forward rank of a consuming chart: inputs are no longer pinned, but all
output functions must remain representable at the end."""
from .charts import Basis
from .affine_chart import Chart,rebase
from .frontier_order import dependencies,remap
from functools import lru_cache
import random

def profile(chart):
    n=chart.n+1;rows=[]
    for i in range(len(chart.gates)+1):
        m=((1<<(n+i))-1)&~1
        rows.append(len(Basis(x&m for x in [*chart.outputs,*[a for g in chart.gates[i:]for a in g]])))
    return rows

def objective(chart):
    p=profile(chart)
    return max(p),sum(p),sum(m.bit_count()for g in chart.gates for m in g)+sum(m.bit_count()for m in chart.outputs)

def order(chart,seed=1,max_states=500000):
    N=len(chart.gates);n=chart.n+1;deps=dependencies(chart);allm=(1<<N)-1
    @lru_cache(None)
    def rank(mask):
        m=((mask<<n)|((1<<n)-1))&~1
        return len(Basis(x&m for x in [*chart.outputs,*[a for i,g in enumerate(chart.gates)if not mask>>i&1 for a in g]]))
    seen=0;rng=random.Random(seed);priority=list(range(N));rng.shuffle(priority)
    @lru_cache(None)
    def dp(mask):
        nonlocal seen
        seen+=1
        if seen>max_states:raise OverflowError('state budget')
        if mask==allm:return rank(mask),rank(mask),()
        options=[]
        for i in priority:
            if mask>>i&1 or deps[i]&~mask:continue
            u=mask|(1<<i);p,s,seq=dp(u);options.append((max(rank(mask),p),rank(mask)+s,(i,)+seq))
        return min(options,key=lambda a:a[:2])
    p,s,seq=dp(0)
    return remap(chart,seq),dict(peak=p,sum=s,states=seen,order=seq)

def optimize(chart,seed=1,sweeps=10,random_masks=64):
    rng=random.Random(seed);best=chart;trace=[];probes=0
    for _ in range(sweeps):
        before=objective(best);idx=list(range(len(best.gates)));rng.shuffle(idx)
        for i in idx:
            width=best.n+1+i;opts={1<<j for j in range(width)}
            opts.update((1<<j)|(1<<k)for j in range(width)for k in range(j))
            opts.update(rng.randrange(1,1<<width)for _ in range(random_masks))
            current=best;cost=objective(best)
            for m in sorted(opts):
                c=rebase(current,i,m);q=objective(c);probes+=1
                if q<cost:cost=q;best=c
        # Order step is exact in this chart; never accept a worse key.
        c,_=order(best,rng.randrange(1<<32))
        if objective(c)<objective(best):best=c
        after=objective(best);trace.append((before,after))
        if before==after:break
    return best,dict(initial=objective(chart),final=objective(best),rounds=trace,probes=probes)
