"""Stream the MAG half of the large trial using exact, reusable grid evaluations."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import gzip
import json
import random
from pathlib import Path

from ..core import IntegrityError, digest, file_digest
from ..domains import maggrav as mag
from ..deep.cohorts import signature
from ..research import verify
from ..research.cohort import dump, load
from ..synthesis import scale
from . import algebra


@lru_cache(maxsize=131072)
def measurements(tree):
    vals = signature(tree)
    if vals is None:
        return None
    train = vals[:len(mag.TRAIN_RS)]
    intervals = tuple((v*(1-mag.DELTA), v*(1+mag.DELTA)) for v in train)
    return vals, intervals


@lru_cache(maxsize=16384)
def options(train):
    # The common scale cancels from the ratios of all interval midpoints.
    return scale.equations().get(scale.ratios(train), ())


@lru_cache(maxsize=8192)
def compiled(answer):
    au = mag._au()
    tree = mag.to_tree(mag.to_answer(answer))
    au.validate(tree, 9)
    grid = mag.TRAIN_RS + mag.HOLD_RS
    vals = tuple(au.value(tree, r, s) for r, s in grid)
    if vals != tuple(verify.rational(answer, r, s) for r, s in grid):
        raise IntegrityError("inconsistent grid interpreter")
    return tree, vals


@lru_cache(maxsize=131072)
def truth(tree, answer):
    return algebra.proportional(tree, compiled(answer)[0])


@lru_cache(maxsize=32768)
def relation(vals, answer):
    predicted = compiled(answer)[1]
    # All training ratios match by construction. Check if this extends to holdout.
    return all(x*predicted[0] == y*vals[0] for x, y in zip(vals, predicted, strict=True))


def decide(vals, factor):
    train = vals[:len(mag.TRAIN_RS)]
    for first, answer in options(train):
        if train[0]*factor > first*10:
            continue
        if relation(vals, answer):
            return answer
        # Rare alias. Evaluate the full interval rule including clipping at 10.
        rows = []
        for (r, s), v in zip(mag.TRAIN_RS+mag.HOLD_RS, vals, strict=True):
            rows.append(["row", "run", r, s, v*factor*(1-mag.DELTA), v*factor*(1+mag.DELTA)])
        task = {"train": rows[:len(train)], "holdout": rows[len(train):]}
        return answer if verify.replay("mag", task, answer) else None
    return None


GRID = [(f"train-{i}", "run", str(r), str(s)) for i, (r, s) in enumerate(mag.TRAIN_RS)]


def rows(seed, n):
    rng = random.Random(seed)
    used = set()
    for _ in range(500*n):
        tree = mag._random_tree(rng, rng.choices((3, 5, 7, 9), (1, 2, 3, 4))[0])
        entry = measurements(tree)
        if entry is None or entry[0] in used:
            continue
        vals, intervals = entry
        used.add(vals)
        factor = mag.Q(rng.randrange(110000000001, 990000000000), 10**11)
        key = digest([(*row, str(lo*factor), str(hi*factor))
                      for row, (lo, hi) in zip(GRID, intervals, strict=True)])
        answer = decide(vals, factor)
        yield key, answer, bool(answer and truth(tree, answer)), 0
        n -= 1
        if n == 0:
            return
        if len(used) == 64:
            used.clear()
    raise RuntimeError("insufficient draws")


def shard(args):
    dest, plan, index = args
    path = dest / f"{index}.jsonl.gz"
    receipt = dest / f"{index}.json"
    seed = int(digest(["mag", plan["seed"], index])[:16], 16)
    if receipt.exists():
        r = load(receipt)
        if (r["plan"], r["sha256"], r["seed"]) != (digest(plan), file_digest(path), seed):
            raise IntegrityError("shard changed")
        return index, r["correct"]
    stats = dict(index=index, seed=seed, n=0, accepted=0, correct=0, steps=0, plan=digest(plan))
    tmp = path.with_suffix(".tmp")
    with gzip.GzipFile(filename=str(tmp), mode="wb", compresslevel=2, mtime=0) as out:
        for row in rows(seed, plan["size"]):
            stats["n"] += 1
            stats["accepted"] += int(row[1] is not None)
            stats["correct"] += row[2]
            out.write((json.dumps(row, separators=(",", ":"))+"\n").encode())
    tmp.replace(path)
    dump(receipt, dict(stats, sha256=file_digest(path)))
    return index, stats["correct"]


def sources():
    return dict(scale.files("mag"), **{p.name: file_digest(p) for p in (Path(__file__), Path(algebra.__file__))})


def run(dest, workers=4, seed=31896647, shards=500, size=10000):
    if min(workers, shards, size) <= 0 or size > 10000:
        raise ValueError("invalid sizes")
    pin = scale.pins("mag")
    dest.mkdir(parents=True, exist_ok=True)
    plan = dict(domain="mag", seed=seed, source=sources(), judge=pin.commit, shards=shards, size=size)
    if (dest / "plan.json").exists() and load(dest / "plan.json") != plan:
        raise IntegrityError("changed plan")
    dump(dest / "plan.json", plan)
    scale.equations()
    with ProcessPoolExecutor(workers) as pool:
        for i, n in pool.map(shard, ((dest, plan, i) for i in range(shards))):
            print(i, n, flush=True)
    pin.check()
    if plan["source"] != sources():
        raise IntegrityError("source changed")
    result = scale.summarize(dest, plan, set())
    dump(dest / "summary.json", result)
    print(result["totals"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    for k, v in dict(workers=4, seed=31896647, shards=500, size=10000).items():
        p.add_argument("--"+k, type=int, default=v)
    run(**vars(p.parse_args()))
