"""Experimental per-family policy learning charged against a common CPU cap.

The generated workloads are development data. No external holdout and no
automatic promotion. Each arm times direct lowering, training, search,
independent verification, policy updates and final replay in one process.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from time import process_time_ns

from omega_qdc4_rsi import candidate, make_cases, normalize, verify_symbolic


def cost(c):
    m = c["certificate"]
    return (m["ccx"] + m["ccz"], m["gates"], c["width"])


def run(arm, seed, budget_ms):
    policies = ("greedy", "largest", "random")
    learned = arm == "adaptive"
    start = process_time_ns()
    limit = budget_ms * 1_000_000
    training = make_cases(148300 + seed, 9) if learned else []
    tasks = [(f, normalize(p)) for f, p in make_cases(782301 + seed, 18)]
    rows = [candidate(p, "direct", 0, 0) for f, p in tasks]
    baseline = sum(cost(c)[0] for c in rows)
    stats = defaultdict(lambda: {k: [0, 0] for k in policies})

    def update(f, k, gain):
        stats[f][k][0] += gain
        stats[f][k][1] += 1

    t0 = process_time_ns()
    for i, (f, p) in enumerate(training):
        p = normalize(p)
        direct = candidate(p, "direct", 0, 0)
        for k in policies:
            c = candidate(p, k, 4, i)
            update(f, k, cost(direct)[0] - cost(c)[0])
    t1 = process_time_ns()
    trace = []
    trial = 0
    while process_time_ns() - start < limit * 0.86:
        epoch, i = divmod(trial, len(tasks))
        f, p = tasks[i]
        if learned:

            def mean(k, f=f):
                total, n = stats[f][k]
                return total / max(n, 1)

            k = (
                max(policies, key=mean)
                if epoch % 4 != 3
                else policies[(epoch // 4 + i) % 3]
            )
        else:
            k = policies[epoch % 3] if arm == "uniform" else arm
        c = candidate(p, k, (2, 4, 8, 12)[epoch % 4], i + epoch * 17)
        if learned:
            update(f, k, cost(rows[i])[0] - cost(c)[0])
        if cost(c) < cost(rows[i]):
            rows[i] = c
        trace.append(k)
        trial += 1
    replay = process_time_ns()
    for (_, p), c in zip(tasks, rows):
        if verify_symbolic(p, c["width"], c["gates"]) != c["certificate"]:
            raise ValueError("independent replay failed")
    totals = [sum(cost(c)[j] for c in rows) for j in range(3)]
    elapsed = process_time_ns() - start
    return {
        "arm": arm,
        "seed": seed,
        "development_cases": len(rows),
        "limit_ns": limit,
        "cpu_ns": elapsed,
        "training_ns": t1 - t0,
        "replay_ns": start + elapsed - replay,
        "trials": trial,
        "trace": trace,
        "baseline": baseline,
        "totals": totals,
        "valid": elapsed <= limit,
        "updates": dict(stats),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--budget-ms", type=int, default=2000)
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 197, 987])
    a = p.parse_args()
    if a.budget_ms <= 0:
        raise ValueError("positive budget")
    rows = []
    for i, s in enumerate(a.seeds):
        arms = ["greedy", "largest", "random", "uniform", "adaptive"]
        for arm in arms[i:] + arms[:i]:
            row = run(arm, s, a.budget_ms)
            rows.append(row)
            print(arm, s, row["valid"], row["totals"], row["cpu_ns"], flush=True)
    a.out.write_text(json.dumps(rows, indent=2) + "\n")
