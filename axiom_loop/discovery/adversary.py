"""Generate indistinguishable list problems and actively find separating inputs."""
import argparse
from collections import Counter
from pathlib import Path
import random

from ..core import IntegrityError, digest
from ..domains import nnps
from ..research import verify
from ..research.cohort import dump, load
from ..synthesis.scale import pins


def distinguish(hypotheses, pool):
    """Choose one probe by minimizing worst-case surviving hypotheses."""
    best = None
    for x in pool:
        counts = Counter()
        for p in hypotheses:
            y = verify.execute(p, x)
            if y is None:
                break
            counts[tuple(y)] += 1
        else:
            if len(counts) > 1:
                proposal = (max(counts.values()), len(x), x)
                if best is None or proposal < best:
                    best = proposal
    return None if best is None else best[-1]


def generate(bank, seed, n):
    rng = random.Random(seed)
    dsl, _ = nnps._import()
    seen = set()
    for _ in range(500*n):
        p = list(rng.choice(bank))
        q = p.copy()
        q[rng.randrange(len(q))] = rng.randrange(nnps.END)
        pair = tuple(sorted((tuple(p), tuple(q))))
        if p == q or pair in seen:
            continue
        xs, ys, witness = [], [], None
        for x in dsl.sample_inputs(rng, n_ex=96):
            a, b = dsl.run(p, x), dsl.run(q, x)
            if a is None or b is None:
                continue
            if a != b:
                witness = x
            elif len(xs) < 5:
                xs.append(x)
                ys.append(a)
            if len(xs) == 5 and witness is not None:
                break
        if len(xs) != 5 or witness is None or not nnps.nondegenerate(xs, ys):
            continue
        task = {"ins": xs, "outs": ys}
        if not all(verify.replay("nnps", task, [*c, nnps.END]) for c in pair):
            raise IntegrityError("bad adversary")
        seen.add(pair)
        yield task, pair, witness
        if len(seen) == n:
            return
    raise RuntimeError("insufficient collisions")


def diagnose(rows):
    counts = Counter()
    for r in rows:
        if not r["passive"]:
            reason = "no_visible_solution"
        elif not r["passive_correct"]:
            reason = "overfit_visible_examples"
        elif "counterexample" in r["failures"]:
            reason = "hidden_sample_missed_error"
        else:
            reason = "survived_probes"
        counts[reason] += 1
    return dict(counts)


def challenge(bank, seed=7359891, n=100):
    dsl, _ = nnps._import()
    rng = random.Random(seed+1)
    records = []
    for t, pair, witness in generate(bank, seed, n):
        query = distinguish(pair, dsl.sample_inputs(rng, n_ex=64))
        hits = 0
        # Both possible worlds share the same visible examples. Use a fresh query pool.
        for truth in pair:
            remaining = pair
            if query is not None:
                y = dsl.run(truth, query)
                remaining = [p for p in pair if verify.execute(p, query) == y]
                if len(remaining) != 1:
                    raise IntegrityError("probe did not separate candidates")
            hits += dsl.run(remaining[0], witness) == dsl.run(truth, witness)
        records.append(dict(key=nnps.key(t), pair=pair, witness=witness, query=query, hits=hits))
    return dict(seed=seed, pairs=n, worlds=2*n, passive=n, active=sum(r["hits"] for r in records),
                queries=2*sum(r["query"] is not None for r in records), digest=digest(records),
                records=records)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    if a.output.exists():
        p.error("output already exists")
    pin = pins("nnps")
    data = challenge(load(a.root / "compact.json")["programs"])
    cases = load(a.root / "hard.json")["rows"]
    data["hard_failures"] = {n: diagnose([r for r in cases if r["length"] == n]) for n in (25, 50, 100)}
    pin.check()
    dump(a.output, data)
    print({k: v for k, v in data.items() if k != "records"})
