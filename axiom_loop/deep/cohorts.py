"""Large parallel task draws. One coordinator assigns unique keys in seed order."""
import argparse
import random
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from .. import memory, rsi
from ..core import digest, file_digest
from ..domains import maggrav as mag
from ..research.cohort import baseline, dump, load


@lru_cache(maxsize=16384)
def signature(tree):
    au = mag._au()
    try:
        au.validate(tree, mag.MAX_NODES)
    except ValueError:
        return None
    vals = tuple(au.value(tree, r, s) for r, s in mag.TRAIN_RS + mag.HOLD_RS)
    if min(vals) <= 0 or max(vals) > 10**6 * min(vals) or len(set(vals)) == 1:
        return None
    return vals


def draws(args):
    seed, domain, n = args
    rng = random.Random(seed)
    if domain == "nnps":
        return rsi.DOMAINS[domain].make_tasks(seed, n)
    # Match the weighted grammar draw. Use exact grid values for within-batch
    # deduplication instead of symbolic strings. This changes the sampling law.
    tasks, seen = [], set()
    for _ in range(500*n):
        tree = mag._random_tree(rng, rng.choices((3, 5, 7, 9), (1, 2, 3, 4))[0])
        vals = signature(tree)
        if vals is None or vals in seen:
            continue
        seen.add(vals)
        scale = mag.Q(rng.randint(11, 99), 10)
        task = {"hidden": {"law": repr(tree), "scale": str(scale)}}
        for part, grid, vs in (("train", mag.TRAIN_RS, vals), ("holdout", mag.HOLD_RS, vals[len(mag.TRAIN_RS):])):
            tag = "train-" if part == "train" else "hold-"
            task[part] = [[tag+str(i), "run", str(r), str(s), str(v*scale*(1-mag.DELTA)),
                           str(v*scale*(1+mag.DELTA))] for i, ((r, s), v) in enumerate(zip(grid, vs))]
        tasks.append(task)
        if len(tasks) == n:
            return tasks
        if len(tasks) % 64 == 0:
            seen.clear()
    raise RuntimeError("insufficient valid draws")


def prepare(run, out, previous, workers, seeds=50, generations=100, tests=1000, gate=240):
    system, folder, used, card, records = baseline(run)
    if min(seeds, generations, tests, gate, workers) < 1:
        raise ValueError("positive counts required")
    prev = load(previous / "data/plan.json")
    if prev["ledger"] != records[-1]["hash"]:
        raise ValueError("incompatible parent")
    for d, keys in load(previous / "data/reserved.json").items():
        used[d].update(keys)
    for i in range(prev["seeds"]):
        for row in load(previous / f"out/{i}/candidate/history.json"):
            for d in used:
                if row[d]["practice"]:
                    used[d].add(row[d]["practice"])
    plan = dict(seeds=seeds, generations=generations, tests=tests, gate=gate,
                budget=card["budget"], alpha=card["alpha"],
                prior_attempts=prev["prior_attempts"]+prev["seeds"],
                parent=system, snapshot=file_digest(folder / memory.FILE),
                ledger=records[-1]["hash"], excluded={d: digest(sorted(v)) for d, v in used.items()},
                primary="paired judge cost, hidden correctness reported separately",
                sampler="exact-grid-v1")
    out.mkdir(parents=True, exist_ok=False)
    dump(out / "plan.json", plan)
    rng = random.Random(digest(plan))
    with ProcessPoolExecutor(workers) as pool:
        for part, count in (("test", tests), ("gate", gate), ("dev", 40), ("train", generations*2)):
            shards = [{d: [] for d in used} for _ in range(seeds)]
            for d, mod in rsi.DOMAINS.items():
                target = count * seeds
                accepted = 0
                for _ in range(200):
                    if accepted >= target:
                        break
                    batches = min(64, max(1, (target-accepted+255)//256))
                    batch = [(rng.getrandbits(63), d, 256) for _ in range(batches)]
                    for rows in pool.map(draws, batch):
                        for t in rows:
                            if accepted == target:
                                break
                            k = mod.novel_key(t)
                            if k in used[d]:
                                continue
                            used[d].add(k)
                            if part in ("train", "dev"):
                                del t["hidden"]
                            shards[accepted % seeds][d].append(t)
                            accepted += 1
                    print(part, d, accepted, target, flush=True)
                if accepted != target:
                    raise RuntimeError("insufficient distinct tasks")
            for i, tasks in enumerate(shards):
                dump(out / f"{part}-{i}.json", tasks)
    dump(out / "reserved.json", {d: sorted(v) for d, v in used.items()})
    dump(out / "seals.json", {p.name: file_digest(p) for p in sorted(out.glob("*.json"))})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "out", "previous"):
        p.add_argument(name, type=Path)
    for name, value in dict(workers=6, seeds=50, generations=100, tests=1000, gate=240).items():
        p.add_argument("--"+name, type=int, default=value)
    prepare(**vars(p.parse_args()))
