"""Fixed input/output placement per candidate. CX-only basis-state workloads."""
from math import isfinite, log1p
from random import Random
from connected import verify, depth, matrix
from sweep import compile_sweep


def profile(n, records):
    if type(n) is not int or not 2 <= n <= 64:
        raise ValueError('width')
    result = {}
    for a,b,r,ns in records:
        if (type(a) is not int or type(b) is not int or a==b or
            not (0<=a<n and 0<=b<n) or (a,b) in result or
            any(type(x) not in (int,float) or not isfinite(x) for x in (r,ns))
            or not 0<=r<0.75 or ns<=0):
            raise ValueError('calibration')
        result[a,b] = r,ns
    if not result or any((b,a) not in result for a,b in result):
        raise ValueError('bidirectional calibrations required')
    return result


def candidates(n, source, links, budget=64):
    if type(budget) is not int or not 1<=budget<=4096:
        raise ValueError('budget')
    source = tuple(source)
    matrix(n,source)
    ids = tuple(range(n))
    rng = Random(2701)
    seen = set()
    for trial in range(budget):
        layout = tuple(rng.sample(ids,n)) if trial else ids
        if layout in seen:
            continue
        seen.add(layout)
        physical = tuple((layout[a],layout[b]) for a,b in source)
        gates = compile_sweep(n,physical,links)
        yield layout,gates


def rank(n, gates, cal):
    finish = [0.]*n
    loss = 0.
    for a,b in gates:
        r,ns = cal[a,b]
        loss -= log1p(-4*r/3)
        finish[a] = finish[b] = max(finish[a],finish[b])+ns
    return loss,max(finish),len(gates)


def select(n, pool, cal):
    return min(pool,key=lambda item:rank(n,item[1],cal))


def failure(n, gates, cal):
    # Independent two-qubit depolarization with mixing probability 4r/3.
    # Propagate each Z parity backwards. Mixing kills nontrivial local parity.
    if not 2<=n<=12:
        raise ValueError('bounded exact distribution')
    total = 0.
    weights = [(1<<a,1<<b,1-4*cal[a,b][0]/3) for a,b in reversed(gates)]
    for mask in range(1<<n):
        value = 1.
        for a,b,w in weights:
            if mask & (a|b):
                value *= w
            if mask & b:
                mask ^= a
        total += value
    return 1-total/(1<<n)


def forward(n,gates,cal):
    # Independent classical population evolution for diagonal basis inputs.
    if not 2<=n<=12:
        raise ValueError('width')
    p = [1.]+[0.]*((1<<n)-1)
    for a,b in gates:
        mix = cal[a,b][0]*4/3
        u,v = 1<<a,1<<b
        q = [p[x^v] if x&u else p[x] for x in range(len(p))]
        p = [(1-mix)*z+mix*(z+q[x^u]+q[x^v]+q[x^u^v])/4 for x,z in enumerate(q)]
    return 1-p[0]


def select_exact(n,pool,cal):
    """Minimize modeled basis failure within the same bounded placement pool."""
    return min(pool,key=lambda item:(failure(n,item[1],cal),len(item[1]),depth(n,item[1])))
