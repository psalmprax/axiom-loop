"""Follow-up to query_transfer. Fixed menus, two questions, no source-aware additions."""
import argparse
from itertools import product
import json

from bench_query_transfer import choose
from bench_active_queries import dataset


def structural():
    # Cover truncation, duplicate removal and order within a single sign
    # and parity class. Also include zeros, very short lists and mixtures.
    patterns = []
    for sign in (-1, 1):
        for start in (1, 2):
            a, b, c = [sign*(start+2*i) for i in range(3)]
            patterns += [(a, b, c, a, a, b), (a, a, a, a), (b, a, c, 0, -a, b, -c)]
    return patterns + [(0,), (0, 0), (1, -2, 0), (-1, 2, -3, 4, -5, 6, 0, 0, 1)]


def compare(start, plan):
    short = [v for k in range(1, 4) for v in product(range(-2, 3), repeat=k)]
    rows = []
    for seed in range(start, start+4):
        for i, (t, target, correct, source) in enumerate(dataset(seed, seed%2 == 0,
                                                                extra_queries=short+structural())):
            arms = {}
            for name, table in (("original", t[:16]), ("structural", t[-16:]),
                                ("mixed", t[list(range(16))+list(range(171,187))]),
                                ("short", t[:171]), ("full", t)):
                for mode in ("trees", "adaptive"):
                    pick, qs, status = choose(table, lambda j: table[j, target], mode, plan)
                    if len(set(qs)) != len(qs) or len(qs) > 2:
                        raise ArithmeticError("query budget")
                    arms[name+"_"+mode] = [int(correct[pick]), qs, status]
            rows.append([seed, i, source, arms])
    summary = {}
    for key in rows[0][3]:
        data = [x[3][key] for x in rows]
        baseline = [x[3]["original_trees"][0] for x in rows]
        summary[key] = dict(correct=sum(x[0] for x in data), queries=sum(len(x[1]) for x in data),
                            wins=sum(x[0] > y for x,y in zip(data, baseline)),
                            losses=sum(x[0] < y for x,y in zip(data, baseline)))
    return dict(tasks=len(rows), summary=summary, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", default="cpu")
    args = parser.parse_args()
    print(json.dumps({k: compare(s, args.plan) for k,s in
                      [("development", 37300), ("diagnostic", 49100), ("fresh", 58100)]},
                     allow_nan=False, separators=(",", ":")))
