"""One-label active search, list interventions and certified rational compression."""

import argparse
import itertools
import random
from collections import Counter, defaultdict
from fractions import Fraction as Q
from pathlib import Path
from time import perf_counter

import numpy as np

from ..core import digest
from ..discovery import adversary, egraph, transfer
from ..discovery.landmarks import outputs, require
from ..domains import apedp, maggrav, nnps
from ..research import discovery, verify
from ..research.cohort import dump
from ..synthesis.scale import pins
from .subgoals import draw, properties


def queries(seed=729532, n=100, depth=2):
    if not 1 <= depth <= 3:
        raise ValueError("outside bounded grammar")
    bank = [p for d in range(1, depth + 1) for p in itertools.product(range(nnps.END), repeat=d)]
    dsl, _ = nnps._import()
    rng = random.Random(seed + 1)
    counts, records = Counter(), []
    start = perf_counter()
    for task, pair, witness in adversary.generate(bank, seed, n):
        # The solver sees neither source. Recover competitors from the whole bounded grammar.
        candidates = [p for p in bank if nnps.verify(task, p)]
        require(all(p in candidates for p in pair), "truth missing")
        pool = [
            x
            for x in dsl.sample_inputs(rng, n_ex=64)
            if x not in task["ins"] and all(verify.execute(p, x) is not None for p in candidates)
        ]
        require(pool, "empty query pool")
        active = adversary.distinguish(candidates, pool)
        counts["separable"] += active is not None
        probes = {
            "passive": None,
            "random": pool[0],
            "active": active if active is not None else pool[0],
        }
        tests = [x for x in dsl.sample_inputs(rng, n_ex=128) if x not in task["ins"] + pool][:64]
        require(len(tests) == 64, "insufficient fresh tests")
        for truth in pair:
            ok = {}
            target = outputs(list(truth), tests)
            for name, x in probes.items():
                answer = candidates[0]
                if x is not None:
                    label = dsl.run(list(truth), x)
                    answer = next(p for p in candidates if verify.execute(p, x) == label)
                    require(dsl.run(list(answer), x) == label, "query mismatch")
                require(verify.replay("nnps", task, [*answer, nnps.END]), "invalid hypothesis")
                ok[name] = outputs(list(answer), tests) == target
                counts[name] += ok[name]
                counts[name + "_witness"] += dsl.run(list(answer), witness) == dsl.run(
                    list(truth), witness
                )
            counts["wins"] += ok["active"] and not ok["random"]
            counts["losses"] += ok["random"] and not ok["active"]
            records.append([nnps.key(task), truth, probes, ok, len(candidates)])
    return dict(
        depth=depth,
        seed=seed,
        pairs=n,
        worlds=2 * n,
        bank=len(bank),
        seconds=perf_counter() - start,
        digest=digest(records),
        **counts,
    )


def intervention_rows(tasks, seed):
    rng = random.Random(seed)
    for d in (5, 10, 15, 20):
        counts = Counter()
        features, labels = [], []
        for t in tasks:
            prog = t["hidden"]["prog"]
            changed = list(prog)
            changed[d - 1] = (prog[d - 1] + rng.randrange(1, nnps.END)) % nnps.END
            xs = t["hidden"]["gen_ins"]
            for a, b, y, z in zip(
                outputs(prog[:d], xs),
                outputs(changed[:d], xs),
                outputs(prog, xs),
                outputs(changed, xs),
                strict=True,
            ):
                if any(v is None for v in (a, b, y, z)):
                    counts["undefined"] += 1
                    continue
                require(a != b or y == z, "same intermediate state diverged")
                counts["valid"] += 1
                counts["immediate"] += a != b
                counts["final"] += y != z
                # Include the remaining operation multiset, never its executed result.
                u, v = properties([a, b])
                features.append(
                    [
                        1.0,
                        float(a != b),
                        len(a) != len(b),
                        *u,
                        *v,
                        *abs(u - v),
                        *np.bincount(prog[d:], minlength=nnps.END),
                    ]
                )
                labels.append(int(y != z))
        yield d, counts, np.array(features), np.array(labels)


def mutations(practice, held):
    stats = {}
    train = intervention_rows(practice, 185079)
    test = intervention_rows(held, 527293)
    for (depth, _, x, y), (d, counts, a, b) in zip(train, test, strict=True):
        require(d == depth, "wrong intervention depth")
        model = np.linalg.solve(x.T @ x + np.eye(x.shape[1]), x.T @ y)
        scores = (a @ model).clip(0, 1)
        scores[a[:, 1] == 0] = 0.0
        stats[str(d)] = dict(
            counts,
            false_negatives=int(((scores < 0.5) & (b == 1)).sum()),
            false_positives=int(((scores >= 0.5) & (b == 0)).sum()),
            brier=float(np.mean((scores - b) ** 2)),
            immediate_brier=float(np.mean((a[:, 1] - b) ** 2)),
        )
    return stats


def compress(nodes=7):
    au = maggrav._au()
    bank = au.grammar(nodes)
    classes, records = defaultdict(list), []
    counts = Counter()
    grid = [(Q(r, 3), Q(s, 5)) for r, s in itertools.product((1, 4, 9), (1, 3, 7))]
    x = np.array(grid, dtype=float)
    for t in bank:
        length = au.validate(t)
        key = tuple(au.value(t, r, s) for r, s in ((Q(2), Q(1, 2)), (Q(3), Q(1, 3))))
        for rep in classes[key]:
            if egraph.equivalent(t, rep):
                break
            counts["spurious_bucket_matches"] += 1
        else:
            classes[key].append(t)
            rep = t
        cost = au.validate(rep)
        require(cost <= length, "grammar ordering")
        if cost < length:
            require(au.sp.cancel(au.symbolic(t) - au.symbolic(rep)) == 0, "rewrite disagreement")
            counts["shortened"] += 1
            counts["saved_nodes"] += length - cost
        if cost <= apedp.MAX_NODES:
            p = discovery.translate(maggrav.to_local(maggrav.from_tree(rep)))
            actual = transfer.values(p, x, [1.0] * p.count(transfer.ID["c"]))
            expected = [float(au.value(t, r, s)) for r, s in grid]
            require(np.allclose(actual, expected, rtol=1e-12, atol=1e-12), "transfer changed meaning")
            counts["translated"] += 1
            counts["newly_fits"] += length > apedp.MAX_NODES
        records.append([t, rep])
    return dict(
        grammar=len(bank),
        classes=sum(map(len, classes.values())),
        grid=len(grid),
        digest=digest(records),
        **counts,
    )


def run(dest):
    if dest.exists():
        raise ValueError("use new destination")
    projects = {name: pins(name) for name in ("nnps", "mag")}
    result = {
        "projects": {name: pin.commit for name, pin in projects.items()},
        "queries": queries(),
        "expanded": queries(seed=816719, n=100, depth=3),
        "mutations": mutations(*draw(720, 40)),
        "compression": compress(),
    }
    for pin in projects.values():
        pin.check()
    dump(dest, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    print(run(parser.parse_args().dest))
