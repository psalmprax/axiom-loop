"""Estimate a behavioral prior from independent synthetic teaching demonstrations."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import random

from ..core import IntegrityError, digest, file_digest
from ..domains import nnps
from ..research import verify
from ..research.cohort import dump, load
from .scale import pins


def demonstrate(args):
    seed, count = args
    rng = random.Random(seed)
    dsl, _ = nnps._import()
    counts = Counter()
    keys = []
    for _ in range(count):
        p, xs, ys = dsl.make_task(rng, "idiom")
        task = {"ins": xs, "outs": ys}
        if not verify.replay("nnps", task, (*p, nnps.END)):
            raise IntegrityError("inconsistent demonstration")
        counts[tuple(p)] += 1
        keys.append(nnps.key(task))
    return counts, keys


def priority(counts, probes):
    """Approximate semantic classes affect ranking only, never acceptance."""
    dsl, _ = nnps._import()
    groups = defaultdict(list)
    for p in counts:
        sig = digest([dsl.run(p, x) for x in probes])
        groups[sig].append(p)
    head, tail = [], []
    for members in groups.values():
        members.sort(key=lambda p: (-counts[p], len(p), p))
        head.append((-sum(counts[p] for p in members), members[0]))
        tail.extend(members[1:])
    return [p for _, p in sorted(head)], sorted(tail, key=lambda p: (-counts[p], len(p), p))


def distill(base, dest, workers=6, batches=40, size=10000, seed=377193):
    if dest.exists() or not (1 <= batches <= 100 and 1 <= size <= 10000):
        raise ValueError("use fresh output and bounded counts")
    pin = pins("nnps")
    prior = load(base)
    keys = set(prior["used"])
    counts = Counter()
    with ProcessPoolExecutor(workers) as pool:
        for examples, ids in pool.map(demonstrate, [(seed+i, size) for i in range(batches)]):
            if len(set(ids)) != size or keys.intersection(ids):
                raise IntegrityError("duplicate practice task")
            keys.update(ids)
            counts.update(examples)
    dsl, _ = nnps._import()
    probes = dsl.sample_inputs(random.Random(seed-1), n_ex=32)
    head, tail = priority(counts, probes)
    # Keep the older learned order available after the most probable classes.
    old = list(map(tuple, prior["programs"]))
    programs = list(dict.fromkeys(head + old + tail))
    if len(programs) > 100000:
        raise ValueError("native capacity exceeded")
    pin.check()
    meta = dict(parent=file_digest(base), seed=seed, demonstrations=batches*size,
                unique=len(counts), classes=len(head), probe_digest=digest(probes), order=len(programs))
    dump(dest, dict(meta=meta, programs=programs, used=sorted(keys)))
    print(meta, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--workers", type=int, default=6)
    distill(**vars(p.parse_args()))
