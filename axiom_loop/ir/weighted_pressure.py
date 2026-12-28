"""Exact weighted fixed-ledger interval selection, not a circuit transformation.

A capacity-k path flow along endpoint coordinates retains intervals as unit
shortcuts. Integral residual potentials certify maximum retained weight, even
when the preferred witness is different from the cardinality-only greedy one.
"""

from heapq import heappop, heappush


def _problem(intervals, weights, cap):
    if (type(cap) is not int or cap < 0 or len(intervals) != len(weights)
        or any(type(w) is not int or w <= 0 for w in weights)):
        raise ValueError("bad capacity or weights")
    if any(type(a) is not int or type(b) is not int or not 0 <= a < b for a,b in intervals):
        raise ValueError("bad interval")
    points = sorted({t for iv in intervals for t in iv})
    idx = {t:i for i,t in enumerate(points)}
    arcs = [(idx[a],idx[b],w) for (a,b),w in zip(intervals,weights,strict=True)]
    return points, arcs


def verify_weighted_pressure(intervals, weights, cap, witness):
    """Independent integer proof using feasible selection and residual costs."""
    points, arcs = _problem(intervals,weights,cap)
    if set(witness) != {"disturbed","potentials"}:
        raise ValueError("bad certificate schema")
    cuts, prices = witness["disturbed"], witness["potentials"]
    if (not isinstance(cuts,list) or not isinstance(prices,list)
        or any(type(i) is not int or not 0 <= i < len(arcs) for i in cuts)
        or sorted(set(cuts)) != cuts or len(prices) != len(points)
        or any(type(v) is not int for v in prices)):
        raise ValueError("bad certificate indices or potentials")
    dropped = set(cuts)
    delta = [0]*len(points)
    lost = 0
    for i,(a,b,w) in enumerate(arcs):
        reduced = -w + prices[a] - prices[b]
        if i in dropped:
            if reduced < 0: raise ValueError("negative residual interval arc")
            lost += w
        else:
            if reduced > 0: raise ValueError("negative reverse residual interval arc")
            delta[a] += 1
            delta[b] -= 1
    live,peak = 0,0
    for i in range(len(points)):
        live += delta[i]
        if not 0 <= live <= cap: raise ValueError("capacity exceeded")
        peak = max(peak,live)
        if i+1 == len(points): continue
        # Flow on the forward timeline arc is cap-live; reverse is residual
        # iff that flow is positive. Check both residual directions.
        cost = prices[i]-prices[i+1]
        if live and cost < 0: raise ValueError("negative residual timeline arc")
        if live < cap and cost > 0: raise ValueError("negative reverse timeline arc")
    if live: raise ValueError("unbalanced endpoints")
    return {"minimum_weight_disturbed":lost,"intervals_disturbed":len(cuts),"remaining_peak":peak,"coordinates":len(points)}


def minimum_weighted_disturbance(intervals, weights, cap):
    points, arcs = _problem(intervals,weights,cap)
    n=len(points)
    if not n:
        witness={"disturbed":[],"potentials":[]}
        return witness,verify_weighted_pressure(intervals,weights,cap,witness)
    adj=[[] for _ in points]
    def add(a,b,c,k):
        f=[b,len(adj[b]),c,k]
        r=[a,len(adj[a]),0,-k]
        adj[a].append(f);adj[b].append(r)
        return f
    for a in range(n-1):add(a,a+1,cap,0)
    shortcut=[add(a,b,1,-w) for a,b,w in arcs]
    # Initial potentials from forward DAG shortest paths. Artificial zero-cost
    # timeline arcs are included even when cap=0, making all nodes reachable.
    p=[0]*n
    for a in range(n):
        if a+1<n:p[a+1]=min(p[a+1],p[a])
        for b,_,c,k in adj[a]:
            if b>a:p[b]=min(p[b],p[a]+k)
    remaining=cap
    while remaining:
        dist=[None]*n;pred=[None]*n;dist[0]=0;heap=[(0,0)]
        while heap:
            d,a=heappop(heap)
            if d!=dist[a]:continue
            for j,(b,_,c,k) in enumerate(adj[a]):
                if not c:continue
                reduced=k+p[a]-p[b]
                if reduced<0:raise ValueError("internal negative residual")
                nd=d+reduced
                if dist[b] is None or nd<dist[b]:
                    dist[b]=nd;pred[b]=(a,j);heappush(heap,(nd,b))
        if dist[-1] is None:raise ValueError("missing path")
        maxdist=max(d for d in dist if d is not None)
        p=[v+(d if d is not None else maxdist) for v,d in zip(p,dist,strict=True)]
        flow=remaining;a=n-1
        while a:
            b,j=pred[a];flow=min(flow,adj[b][j][2]);a=b
        a=n-1
        while a:
            b,j=pred[a];e=adj[b][j];e[2]-=flow;adj[a][e[1]][2]+=flow;a=b
        remaining-=flow
    witness={"disturbed":[i for i,e in enumerate(shortcut) if e[2]],"potentials":p}
    return witness,verify_weighted_pressure(intervals,weights,cap,witness)
