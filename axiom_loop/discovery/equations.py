"""Induce reusable rational operators, search their inverses, and certify results."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import random

import numpy as np

from ..core import IntegrityError, digest
from ..deep import laws
from ..domains import maggrav as mag
from ..research import verify
from ..research.cohort import load, dump
from ..synthesis import operators, scale
from . import egraph
from .hard import original


def contexts(tree):
    """Extract paths with a hole at any internal subtree."""
    if isinstance(tree, str):
        return
    op, x, y = tree
    for inner, sibling, kind in ((x, y, "+*/".index(op)), (y, x, 3 if op == "/" else "+*".index(op))):
        tokens = tuple(mag.to_local(mag.from_tree(sibling)))
        if len(tokens) > 7:
            continue
        head = (kind, tokens)
        yield (head,)
        for tail in contexts(inner):
            if len(tail) < 3:
                yield (head, *tail)


def mine(paths):
    counts = Counter()
    for path in paths:
        for row in load(path)["domains"]["mag"]["rows"]:
            if not row["answer"]:
                continue
            tree = mag.to_tree(mag.to_answer(row["answer"]))
            counts.update(c for c in set(contexts(tree)) if len(c) >= 2)
    result = []
    for code, n in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        if n < 2 or len(result) >= 48:
            break
        if not operators.certify(code):
            raise IntegrityError("failed operator inverse")
        result.append(dict(code=code, support=n))
    return result


@lru_cache(maxsize=2048)
def vector(tokens):
    return np.array([float(verify.rational(tokens, r, s)) for r, s in mag.TRAIN_RS])


def invert(values, code):
    for kind, other in code:
        x = vector(tuple(other))
        if kind == 0:
            values = values-x
        elif kind == 1:
            values = values/x
        elif kind == 2:
            values = values*x
        elif kind == 3:
            values = x/values
        else:
            raise ValueError("invalid inverse")
    return values


def complexity(v):
    # Rank by the size of the first near-integral convergent at each coordinate.
    x = np.maximum(1e-20, v)
    total = np.log1p(x)
    for _ in range(5):
        rem = np.abs(x-np.rint(x))
        alive = rem > 1e-7
        x = np.where(alive, 1/np.maximum(rem, 1e-10), 0.)
        total += np.log1p(x)
    return total.sum(axis=1)


def search(train, library, limit, width=48, rounds=7):
    if limit not in (31, 63) or not 1 <= width <= 256 or not 1 <= rounds <= 12:
        raise ValueError("invalid expression limits")
    atlas = laws.catalogue()
    index = operators.absolute_index()
    au = mag._au()
    rows = au.records([mag._dec(au, r) for r in train])
    if [(mag.Q(r[2]), mag.Q(r[3])) for r in train] != mag.TRAIN_RS:
        raise ValueError("grid required")
    mids = np.array([float((mag.Q(r[4])+mag.Q(r[5]))/2) for r in train])
    if not (np.isfinite(mids) & (mids > 0)).all():
        raise ValueError("invalid midpoints")
    # Scales from the planted-size stress generator, independent of the hidden tree.
    values = mids/(np.arange(11, 100)[:, None]/10)
    frontier = [(values[i], (), 0) for i in np.argsort(complexity(values))[:width]]
    units = [tuple((k, tuple(t)) for k, t in r["code"]) for r in library]
    for t, _, positive in operators.siblings():
        if len(t) <= 5:
            units.extend(((i, t),) for i in range(4) if positive or i != 2)
    lengths = np.array([sum(1+len(t) for _, t in c) for c in units])
    seen, reserve = set(), []
    probes = dict(lookups=0, tested=0, layers=0)
    for depth in range(rounds):
        if not frontier:
            break
        probes["layers"] += 1
        raw = np.array([v for v, _, _ in frontier])
        with np.errstate(all="ignore"):
            values = np.stack([invert(raw, c) for c in units])
        costs = lengths[:, None] + np.array([k for _, _, k in frontier])
        i, j = np.where((costs < limit) & ((values > 1e-10) & (values < 1e10)).all(axis=2))
        if not len(i):
            break
        v = values[i, j]
        scores = complexity(v)+.42*costs[i, j]
        keep = np.argsort(scores)[:width*10]
        next_layer = []
        for h in keep:
            key = v[h].round(9).tobytes()
            if key in seen:
                continue
            seen.add(key)
            code = frontier[j[h]][1]+units[i[h]]
            next_layer.append((v[h], code, int(costs[i[h], j[h]])))
            if len(next_layer) == width:
                break
        parents = frontier
        frontier = next_layer
        reserve.extend(frontier[:6])
        # Include all residuals in exact catalogue matching, even those outside the beam.
        distance, match = index.query(v, distance_upper_bound=1e-7)
        probes["lookups"] += len(v)
        hits = {}
        for h in np.flatnonzero(np.isfinite(distance)):
            if costs[i[h], j[h]]+atlas.size[match[h]] > limit:
                continue
            code = parents[j[h]][1]+units[i[h]]
            hits[operators.splice(code, atlas.tokens(match[h]))] = code
        for answer in sorted(hits, key=lambda a: (len(a), a)):
            tree = mag.to_tree(mag.to_answer(answer))
            try:
                au.validate(tree, limit)
            except ValueError:
                continue
            probes["tested"] += 1
            if mag.train_interval(au, tree, rows) is not None:
                return answer, hits[answer], probes
    return operators.join_beam(reserve, limit, rows, probes)


def inspect(task, answer, limit):
    tree = mag.to_tree(mag.to_answer(answer))
    au = mag._au()
    au.validate(tree, limit)
    train, holdout = [au.records([mag._dec(au, r) for r in task[k]]) for k in ("train", "holdout")]
    interval = mag.train_interval(au, tree, train)
    passed = interval is not None and mag.robust(au, tree, interval, holdout)
    lo, hi = mag.Q(-10), mag.Q(10)
    for row in task["train"]:
        v = verify.rational(answer, mag.Q(row[2]), mag.Q(row[3]))
        lo, hi = max(lo, mag.Q(row[4])/v), min(hi, mag.Q(row[5])/v)
    independent = lo <= hi and all(mag.Q(r[4]) <= lo*v <= hi*v <= mag.Q(r[5])
                                   for r in task["holdout"]
                                   for v in [verify.rational(answer, mag.Q(r[2]), mag.Q(r[3]))])
    if passed != independent:
        raise IntegrityError("extended replay disagreement")
    return passed


def evaluate(args):
    task, prior, limit, library = args
    if prior:
        answer, code, work = prior, (), {}
    else:
        answer, code, work = search(task["train"], library, limit)
    proof = None
    if answer:
        if code and not operators.certify(code):
            raise IntegrityError("invalid inverse")
        tree, proof = egraph.simplify(mag.to_tree(mag.to_answer(answer)), limit)
        short = mag.to_local(mag.from_tree(tree))
        if not inspect(task, short, limit):
            if prior:
                raise IntegrityError("invalid baseline")
            short = None
    else:
        short = None
    return dict(key=mag.key(task), answer=short, uncompressed=answer, inverse=code,
                previous=bool(prior), correct=bool(short and mag.truth(task, short)),
                work=work, proof=proof, limit=limit)


def large(rng, n):
    au = mag._au()
    seen = set()
    for _ in range(n*500):
        tree = mag._random_tree(rng, 63)
        try:
            au.validate(tree, 63)
        except ValueError:
            continue
        factor = mag.Q(rng.randint(11, 99), 10)
        values = {au.value(tree, r, s) for r, s in mag.TRAIN_RS}
        if len(values) < 2:
            continue
        t = {k: [mag._enc(r) for r in mag._rows(au, tree, factor, grid, k)]
             for k, grid in (("train", mag.TRAIN_RS), ("holdout", mag.HOLD_RS))}
        t["hidden"] = {"law": repr(tree)}
        if mag.key(t) in seen:
            continue
        seen.add(mag.key(t))
        yield t
        if len(seen) == n:
            return
    raise RuntimeError("no valid 63-node draw")


def study(base, dest, workers=3, larger=12):
    if dest.exists() or larger < 1:
        raise ValueError("new output required")
    pin = scale.pins("mag")
    folder = Path(__file__).resolve().parents[2] / "runs/synthesis"
    library = mine([folder / "long.json", folder / "long2.json"])
    report = load(base)
    tasks = original(report)[report["n"]:]
    jobs = [(t, r["answer"], 31, library)
            for t, r in zip(tasks, report["domains"]["mag"]["rows"], strict=True)]
    jobs += [(t, None, 63, library) for t in large(random.Random(report["seed"]+888), larger)]
    rows = []
    with ProcessPoolExecutor(workers) as pool:
        for i, row in enumerate(pool.map(evaluate, jobs)):
            print(i, row["previous"], row["correct"], flush=True)
            rows.append(row)
    pin.check()
    dump(dest, dict(tasks=digest([j[0] for j in jobs]), library=library, rows=rows, seed=report["seed"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--larger", type=int, default=12)
    study(**vars(p.parse_args()))
