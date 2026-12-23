"""Exploratory two-query teacher for the NNPS DSL. Separate from RANKER-GPU-001."""
from collections import defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
import random

import numpy as np

import dsl
from axiom_loop import vocab
from axiom_loop.investigation.active_queries import make_table, episode, leave_one_out
from axiom_loop.research.verify import execute

PROGRAMS = tuple(p for k in range(1, 4) for p in product(range(24), repeat=k))


def dataset(seed, narrow, count=96, extra_queries=()):
    if dsl.NAMES != vocab.NNPS_OPS:
        raise ValueError("changed NNPS language")
    rng = random.Random(seed)
    visible = dsl.sample_inputs(rng)
    if narrow:
        visible = [[rng.randrange(3) for _ in x] for x in visible]
    queries = dsl.sample_inputs(rng, 12) + [[rng.randrange(-2, 3) for _ in range(rng.randrange(1, 6))]
                                           for _ in range(4)]
    queries.extend(list(q) for q in extra_queries)
    # The judge uses a fresh stream. The selector never sees its inputs.
    held = dsl.sample_inputs(random.Random(seed+10**6), 32)
    groups = defaultdict(list)
    for p in PROGRAMS:
        signature = tuple(tuple(dsl.run(p, x)) for x in visible)
        if len(set(signature)) >= 3:
            groups[signature].append(p)
    pool = [(key, i) for key, group in groups.items() if 2 <= len(group) <= 4096 for i in range(len(group))]
    rows, cache = [], {}
    for key, target in rng.sample(pool, count):
        group = groups[key]
        if key not in cache:
            table = make_table(group, queries)
            for p in group:
                if any(tuple(execute(p, x)) != out for x, out in zip(visible, key)):
                    raise ArithmeticError("visible semantics differ")
            # Cross-check the categorical ids against the independent NNPS interpreter.
            for j, x in enumerate(queries):
                labels = {}
                for i, p in enumerate(group):
                    label = tuple(dsl.run(p, x))
                    if table[j, i] != labels.setdefault(label, len(labels)):
                        raise ArithmeticError("query semantics differ")
            cache[key] = table
        table = cache[key]
        correct = tuple(all(execute(p, x) == dsl.run(group[target], x) for x in held) for p in group)
        if not correct[target]:
            raise ArithmeticError("oracle error")
        rows.append((table, target, correct, group[target]))
    return rows


def play(row, mode, weights, rng, backend=None):
    table, target, correct, _ = row
    pick, gradient, queries, left = episode(table, lambda j: table[j, target], mode, weights, rng, backend)
    return int(correct[pick]), gradient, queries, left


def train(data, seed):
    rng = np.random.default_rng(seed)
    weights = np.zeros(6)
    for i in rng.permutation(len(data)):
        weights += .12*play(data[i], "imitate", weights, rng)[1]
    result = {"pre": weights.copy()}
    # Same tasks, trajectory count and starting vector. This is not equal FLOPs.
    post, rl = weights.copy(), weights.copy()
    mixed = 0
    for i in rng.permutation(len(data)):
        group = [play(data[i], "sample", rl, rng) for _ in range(8)]
        rewards = [v[0] for v in group]
        mixed += int(len(set(rewards)) > 1)
        rl += .35*leave_one_out(rewards, [v[1] for v in group])
        # Eight identical deterministic teacher trajectories have the
        # same mean as one. Evaluate all eight for explicit accounting.
        post += .12*np.mean([play(data[i], "imitate", post, rng)[1] for _ in range(8)], axis=0)
    result.update(post=post, rl=rl)
    return result, mixed


def run(backend=None):
    train_data = sum([dataset(27200+i, i%2 == 0) for i in range(4)], [])
    tasks = sum([dataset(37300+i, i%2 == 0) for i in range(4)], [])
    # Exclude every held-out source program from all training targets.
    reserved = {row[3] for row in tasks}
    train_data = [row for row in train_data if row[3] not in reserved]
    report = {"train_tasks": len(train_data), "test_tasks": len(tasks), "grammar": len(PROGRAMS),
              "dsl_sha256": hashlib.sha256(Path(dsl.__file__).read_bytes()).hexdigest(),
              "training": [], "results": {}}
    models = {}
    for seed in (51, 52, 53):
        params, mixed = train(train_data, seed)
        report["training"].append(dict(seed=seed, mixed=mixed, weights={k:v.tolist() for k,v in params.items()}))
        models.update({f"{name}-{seed}":w for name,w in params.items()})
    eligible = [i for i, row in enumerate(tasks) if np.any(row[0] != row[0][:, :1])]
    report["queryable_indices"] = eligible
    report["distinct_sources"] = len(reserved)
    for name in ("none", "random", "random_split", "minimax", *models):
        rng = np.random.default_rng(92172)
        values = [play(row, "greedy" if name in models else name, models.get(name), rng,
                       backend if name == "minimax" else None) for row in tasks]
        report["results"][name] = dict(correct=sum(x[0] for x in values),
            queryable_correct=sum(values[i][0] for i in eligible),
            singleton=sum(x[3] == 1 for x in values), queries=sum(len(x[2]) for x in values),
            verdicts="".join(str(x[0]) for x in values), actions=[x[2] for x in values])
    # Enumerate both random baselines exactly without resampling the judge.
    def expected(t, target, correct, live, available, split_only, depth):
        if not depth or len(live) == 1:
            return float(correct[live[0]])
        options = [j for j in available if any(t[j, i] != t[j, live[0]] for i in live)]
        if not options:
            return float(correct[live[0]])
        allowed = options if split_only else available
        return sum(expected(t, target, correct, [i for i in live if t[j, i] == t[j, target]],
                            [k for k in available if k != j], split_only, depth-1)
                   for j in allowed)/len(allowed)

    for name in ("random", "random_split"):
        report["results"][name]["expected_correct"] = sum(
            expected(t, target, correct, list(range(len(correct))), list(range(len(t))),
                     name == "random_split", 2) for t, target, correct, _ in tasks)
    return report


if __name__ == "__main__":
    print(json.dumps(run(), separators=(",", ":"), allow_nan=False))
