"""Minimum number of original intervals to disturb under a fixed capacity profile.

Primal witness: discard the longest remaining interval on each overflow.
Dual witness: a set of instants charges every interval it hits exactly once,
minus the sum of available capacities there. Verification uses only integer
arithmetic and does not require trusting either optimization procedure.
"""

from bisect import bisect_left
from collections import Counter, defaultdict


def _validate(intervals, extra, cap):
    if type(cap) is not int or cap < 0:
        raise ValueError("invalid capacity")
    for group in (intervals, extra):
        for a, b in group:
            if type(a) is not int or type(b) is not int or not 0 <= a < b:
                raise ValueError("expected nonempty half-open integer interval")


def verify_pressure(intervals, extra, cap, witness):
    """Check feasibility and a matching lower bound from distinct hit intervals."""
    _validate(intervals, extra, cap)
    cuts, prices = witness["disturbed"], witness["points"]
    if (
        any(type(i) is not int or not 0 <= i < len(intervals) for i in cuts)
        or any(type(t) is not int or t < 0 for t in prices)
        or sorted(set(cuts)) != cuts
        or sorted(set(prices)) != prices
    ):
        raise ValueError("bad witness indices")
    excluded = set(cuts)
    changes = Counter()
    hits = 0
    for i, (a, b) in enumerate(intervals):
        if i not in excluded:
            changes[a] += 1
            changes[b] -= 1
        hits += bisect_left(prices, b) > bisect_left(prices, a)
    charge = cap * len(prices)
    for a, b in extra:
        changes[a] -= 1
        changes[b] += 1
        charge += bisect_left(prices, b) - bisect_left(prices, a)
    demand = 0
    for t in sorted(changes):
        demand += changes[t]
        if demand > cap:
            raise ValueError("remaining intervals exceed capacity")
    if hits - charge != len(cuts):
        raise ValueError("unmatched lower bound")
    return {
        "minimum_disturbed": len(cuts),
        "distinct_hits": hits,
        "capacity_charge": charge,
    }


def minimum_disturbance(intervals, extra, cap):
    """Allow even instantaneous use of all extra slots, ignoring routing costs."""
    _validate(intervals, extra, cap)
    changes = Counter()
    enters, leaves = defaultdict(list), defaultdict(list)
    for a, b in extra:
        changes[a] += 1
        changes[b] -= 1
    for i, (a, b) in enumerate(intervals):
        enters[a].append(i)
        leaves[b].append(i)
    active, kept, cuts = set(), set(), []
    prior = {}
    best = (0, None)
    slots = cap
    for t in sorted(changes.keys() | enters.keys() | leaves.keys()):
        slots += changes[t]
        active.difference_update(leaves.get(t, ()))
        kept.difference_update(leaves.get(t, ()))
        if t in enters:
            prior[t] = best
            active.update(enters[t])
            kept.update(enters[t])
        if len(active) <= slots:
            continue
        while len(kept) > slots:
            i = max(kept, key=lambda j: (intervals[j][1], j))
            kept.remove(i)
            cuts.append(i)
        # When adding t after p, newly hit active intervals have start > p.
        # Enumerate their possible earliest starts using prefix optima.
        for count, a in enumerate(
            sorted((intervals[i][0] for i in active), reverse=True), 1
        ):
            value, link = prior[a]
            if value + count - slots > best[0]:
                best = (value + count - slots, (t, link))
    points = []
    link = best[1]
    while link is not None:
        t, link = link
        points.append(t)
    witness = {"disturbed": sorted(cuts), "points": points[::-1]}
    return witness, verify_pressure(intervals, extra, cap, witness)
