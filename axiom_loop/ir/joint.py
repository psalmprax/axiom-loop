"""Finite mixed-integer schedule extraction with independent emission checks.

One candidate and start per job. Jobs sharing registered wires respect source
order. Disjoint jobs can overlap. Scratch intervals extend from the first to
last gate using each local scratch wire. The whole program is supplied as jobs,
so there is no ambient occupancy parameter. No measurement or dirty scratch.
"""

from collections import defaultdict
from heapq import heappop, heappush

import numpy as np
from apedp_dyn.axiom_ir_schedule import validate_jobs, verify_schedule
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix


def alternative(circuit, starts):
    if circuit.wires != tuple(range(len(circuit.wires))) or circuit.logical != tuple(
        range(len(circuit.logical))
    ):
        raise ValueError("expected contiguous logical then clean wires")
    return {
        "gates": list(map(list, circuit.gates)),
        "scratch": len(circuit.clean),
        "starts": list(starts),
    }


def extract(jobs, width, cap, *, seconds=30):
    """Minimize Toffoli-like gates, then gates, then physical clean slots."""
    validate_jobs(jobs, width, cap)
    if not np.isfinite(seconds) or seconds <= 0:
        raise ValueError("time limit")
    options, groups, uses = [], [], defaultdict(dict)
    for i, job in enumerate(jobs):
        group = []
        for j, choice in enumerate(job["choices"]):
            gates = choice["gates"]
            touches = defaultdict(list)
            for t, gate in enumerate(gates):
                for w in gate[1:]:
                    if w >= len(job["wires"]):
                        touches[w - len(job["wires"])].append(t)
            for start in choice["starts"]:
                intervals = [
                    (start + v[0], start + v[-1] + 1, k) for k, v in touches.items()
                ]
                k = len(options)
                group.append(k)
                options.append((i, j, start, start + len(gates), intervals))
                for a, b, _ in intervals:
                    for tick, delta in ((a, 1), (b, -1)):
                        uses[tick][k] = uses[tick].get(k, 0) + delta
        groups.append(group)
    n = len(options)
    ri, ci, coeff, lo, hi = [], [], [], [], []

    def constraint(row, lower, upper):
        for k, v in row.items():
            ri.append(len(lo))
            ci.append(k)
            coeff.append(v)
        lo.append(lower)
        hi.append(upper)

    previous = {}
    for i, job in enumerate(jobs):
        constraint(dict.fromkeys(groups[i], 1), 1, 1)
        for before in {previous[q] for q in job["wires"] if q in previous}:
            row = {k: options[k][3] for k in groups[before]}
            row.update({k: -options[k][2] for k in groups[i]})
            constraint(row, -np.inf, 0)
        previous.update(dict.fromkeys(job["wires"], i))
    live = {}
    for tick in sorted(uses):
        for k, delta in uses[tick].items():
            live[k] = live.get(k, 0) + delta
            if not live[k]:
                del live[k]
        if live:
            constraint({**live, n: -1}, -np.inf, 0)
    gate_bound = sum(max(len(c["gates"]) for c in j["choices"]) for j in jobs)
    cost = []
    for i, j, *_ in options:
        gates = jobs[i]["choices"][j]["gates"]
        t = sum(g[0] in ("CCX", "CCZ") for g in gates)
        cost.append((t * (gate_bound + 1) + len(gates)) * (cap + 1))
    if max(cost) * len(jobs) >= 2**52:
        raise ValueError("objective exceeds safe integer precision")
    matrix = coo_matrix((coeff, (ri, ci)), shape=(len(lo), n + 1)).tocsc()
    result = milp(
        cost + [1],
        integrality=np.ones(n + 1),
        bounds=Bounds(0, [1] * n + [cap]),
        constraints=LinearConstraint(matrix, lo, hi),
        options={"time_limit": seconds, "mip_rel_gap": 0.0},
    )
    if result.status == 2:
        return {"status": "INFEASIBLE_IN_FINITE_PORTFOLIO"}
    if result.status != 0 or result.x is None:
        return {"status": "UNKNOWN", "solver_status": int(result.status)}
    selected = [opt for opt, x in zip(options, result.x) if x > 0.5]
    if [r[0] for r in selected] != list(range(len(jobs))):
        raise ValueError("invalid integer selection")
    placements = [
        {"choice": j, "start": t, "slots": [None] * len(iv)}
        for i, j, t, _, iv in selected
    ]
    active, free, peak = [], [], 0
    for a, b, i, q in sorted(
        (a, b, i, q) for i, _, _, _, iv in selected for a, b, q in iv
    ):
        while active and active[0][0] <= a:
            heappush(free, heappop(active)[1])
        if free:
            slot = heappop(free)
        else:
            slot = peak
            peak += 1
        placements[i]["slots"][q] = slot
        heappush(active, (b, slot))
    stream = []
    for i, j, start, _, _ in selected:
        mapping = jobs[i]["wires"] + [width + s for s in placements[i]["slots"]]
        for offset, (op, *q) in enumerate(jobs[i]["choices"][j]["gates"]):
            stream.append((start + offset, i, [op, *(mapping[x] for x in q)]))
    gates = [g for _, _, g in sorted(stream)]
    metrics = {
        "width": width + peak,
        "scratch": peak,
        "gates": len(gates),
        "toffoli": sum(g[0] in ("CCX", "CCZ") for g in gates),
        "duration": max(r[3] for r in selected),
    }
    out = {
        "status": "OPTIMAL_IN_FINITE_PORTFOLIO",
        "placements": placements,
        "stream": gates,
        "metrics": metrics,
    }
    out["certificate"] = verify_schedule(jobs, width, cap, out)
    return out
