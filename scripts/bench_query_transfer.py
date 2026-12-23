"""Exploratory paired transfer across allowed query pools. No model fitting."""
import argparse
from collections import Counter
import json
from itertools import product

import numpy as np
from axiom_gtc.adaptive_design import solve_two, next_action
from axiom_loop.investigation.active_queries import episode

from bench_active_queries import dataset


def choose(table, observe, mode, plan):
    """Select a program with at most two queries. No access to judge verdicts."""
    if mode == "trees":
        pick, _, queries, _ = episode(table, observe, "minimax")
        return pick, queries, "greedy"
    if mode not in ("classes", "adaptive"):
        raise ValueError("invalid mode")
    # Equivalent only on the allowed rows. The first program in each
    # class retains the original grammar's preference for short programs.
    t, first = np.unique(table, axis=1, return_index=True)
    order = np.argsort(first)
    t, first = t[:, order], first[order]
    n = len(first)
    if n == 1:
        return int(first[0]), [], "constant"
    status = "greedy"
    if mode == "adaptive":
        status = "over_budget"
        if n <= 64:
            result = solve_two(t, [0]*len(t), plan=plan)
            query = result["first"]
            status = "no_guarantee"
            if query is not None:
                # Replay every possible observation first. The proof concerns
                # only these signatures, never unseen lists.
                follow = {}
                for label in np.unique(t[query]):
                    live = np.flatnonzero(t[query] == label).tolist()
                    j = next_action(result, live)
                    if len(live) > 1 and (j is None or j == query or len(set(t[j, live])) != len(live)):
                        raise ArithmeticError("invalid second question")
                    follow[label] = j
                y = observe(query)
                if y not in follow:
                    raise ValueError("observation outside candidate set")
                live = np.flatnonzero(t[query] == y)
                actions = [query]
                j = follow[y]
                if j is not None:
                    actions.append(j)
                    live = live[t[j, live] == observe(j)]
                if len(live) != 1:
                    raise ValueError("no compatible query signature")
                return int(first[live[0]]), actions, "guaranteed_on_pool"
    pick, _, queries, _ = episode(t, observe, "minimax")
    return int(first[pick]), queries, status


def compare(start, plan):
    # All one-, two- and three-element lists on a five-symbol alphabet.
    extra = [v for k in (1, 2, 3) for v in product(range(-2, 3), repeat=k)]
    rows = []
    for seed in range(start, start+4):
        for i, (table, target, correct, source) in enumerate(dataset(seed, seed%2 == 0, extra_queries=extra)):
            arms = {}
            for size in (16, 171):
                t = table[:size]
                for mode in ("trees", "classes", "adaptive"):
                    pick, actions, status = choose(t, lambda j: t[j, target], mode, plan)
                    if len(set(actions)) != len(actions) or len(actions) > 2:
                        raise ArithmeticError("query budget")
                    arms[f"{mode}_{size}"] = [int(correct[pick]), actions, status]
            rows.append([seed, i, source, arms])
    summary = {}
    for key in rows[0][3]:
        data = [x[3][key] for x in rows]
        summary[key] = dict(correct=sum(x[0] for x in data), queries=sum(len(x[1]) for x in data),
                            status=dict(Counter(x[2] for x in data)))
    return dict(tasks=len(rows), summary=summary, rows=rows)


def run(plan="cpu"):
    return {name: compare(base, plan) for name,base in [("original",37300), ("fresh",49100)]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", default="cpu")
    print(json.dumps(run(parser.parse_args().plan), allow_nan=False, separators=(",", ":")))
