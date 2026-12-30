"""Exact topological live-rank screening and coordinate remapping."""
from functools import lru_cache
import random
from .affine_chart import Chart
from .charts import Basis

def dependencies(chart):
    return [(a|b|s)>>(chart.n+1) for a,b,s in chart.gates]

def remap(chart,order):
    if sorted(order)!=list(range(len(chart.gates))):raise ValueError("not a permutation")
    n=chart.n+1;index={old:new for new,old in enumerate(order)}
    def change(m):
        r=m&((1<<n)-1);m>>=n
        while m:
            i=(m&-m).bit_length()-1;m^=1<<i;r|=1<<(n+index[i])
        return r
    gates=tuple(tuple(change(m)for m in chart.gates[i])for i in order)
    if any(m>>(n+i)for i,g in enumerate(gates)for m in g):raise ValueError("noncausal order")
    return Chart(chart.n,gates,tuple(change(m)for m in chart.outputs))

def solve(chart,seed=1,max_states=500000):
    """Minimize peak future prefix rank over all topological orders.

    No cost claim for cleanup or phase witnesses; this is a forward-only
    live-rank lower bound in the fixed presentation.
    """
    ng=len(chart.gates);allm=(1<<ng)-1;n=chart.n+1
    gs=[tuple(m>>n for m in g)for g in chart.gates];deps=dependencies(chart)
    seen=0;rng=random.Random(seed)
    priority=list(range(ng));rng.shuffle(priority)
    @lru_cache(None)
    def rank(mask):
        return len(Basis(m&mask for i,g in enumerate(gs)if not mask>>i&1 for m in g))
    @lru_cache(None)
    def dp(mask):
        nonlocal seen
        seen+=1
        if seen>max_states:raise OverflowError("topological state budget")
        if mask==allm:return (0,0,())
        choices=[]
        for i in priority:
            if mask>>i&1 or deps[i]&~mask:continue
            u=mask|(1<<i);f=rank(u);p,s,order=dp(u)
            choices.append((max(f,p),f+s,(i,)+order))
        if not choices:raise ValueError("dependency cycle")
        return min(choices,key=lambda a:(a[0],a[1]))
    p,s,order=dp(0)
    return remap(chart,order),dict(peak_forward_rank=p,sum_forward_rank=s,order=order,states=seen,
        original_peak=max(rank((1<<i)-1)for i in range(ng+1)))
