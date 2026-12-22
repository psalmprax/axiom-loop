"""One million independent synthetic instances, with reproducible shard receipts."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import gzip
import json
from pathlib import Path
import random

from ..core import IntegrityError, VerifierPin, digest, file_digest
from ..deep.cohorts import signature
from ..deep.laws import Atlas
from ..domains import maggrav as mag, nnps
from ..research import verify
from ..research.cohort import checked, dump, load
from ..research.run import protocol


def ratios(values):
    return tuple(x / values[0] for x in values[1:])


@lru_cache(maxsize=1)
def equations():
    index = {}
    grid = mag.TRAIN_RS
    atlas = Atlas(9)
    for i in range(len(atlas.values)):
        answer = atlas.tokens(i)
        values = tuple(verify.rational(answer, r, s) for r, s in grid)
        index.setdefault(ratios(values), []).append((values[0], answer))
    return index


def propose(train):
    """Look up an exact scale-free signature, then check admissible scale."""
    values = tuple((mag.Q(row[4])+mag.Q(row[5]))/2 for row in train)
    for first, answer in equations().get(ratios(values), ()):
        if values[0] <= first*10:
            return answer
    return None


def law_draws(seed, n):
    rng = random.Random(seed)
    used = set()
    for _ in range(500*n):
        tree = mag._random_tree(rng, rng.choices((3, 5, 7, 9), (1, 2, 3, 4))[0])
        vals = signature(tree)
        if vals is None or vals in used:
            continue
        used.add(vals)
        # 89 original scales cannot yield half a million distinct observations.
        scale = mag.Q(rng.randrange(110000000001, 990000000000), 10**11)
        task = {"hidden": {"law": repr(tree), "scale": str(scale)}}
        for part, grid, vs in (("train", mag.TRAIN_RS, vals), ("holdout", mag.HOLD_RS, vals[len(mag.TRAIN_RS):])):
            tag = "train-" if part == "train" else "hold-"
            task[part] = [[tag+str(i), "run", str(r), str(s), str(v*scale*(1-mag.DELTA)),
                           str(v*scale*(1+mag.DELTA))] for i, ((r, s), v) in enumerate(zip(grid, vs))]
        yield task
        n -= 1
        if n == 0:
            return
        if len(used) == 64:
            used.clear()
    raise RuntimeError("insufficient valid draws")


@lru_cache(maxsize=65536)
def equivalent(law, answer):
    # The hidden symbolic ratio is independent of the measurement scale.
    return mag.truth({"hidden": {"law": law}}, answer)


def mag_rows(seed, n):
    for task in law_draws(seed, n):
        answer = propose(task["train"])
        if answer is not None:
            accepted = mag.verify(task, mag.to_answer(answer))
            if accepted != verify.replay("mag", task, answer):
                raise IntegrityError("equation verifier disagreement")
            if not accepted:
                # The training grid can alias two laws. Do not retry on holdout.
                answer = None
        good = bool(answer and equivalent(task["hidden"]["law"], answer))
        yield [mag.key(task), answer, good, 0]


def pins(domain):
    module = nnps if domain == "nnps" else mag
    return VerifierPin.create(domain, module.ROOT, module.PIN_FILES)


def files(domain):
    here = Path(__file__).parent
    paths = [Path(__file__), here.parent / "research/verify.py", here.parent / "deep/cohorts.py",
             here.parent / "deep/laws.py"]
    if domain == "nnps":
        paths.extend([here / "short.py", here / "batch.cpp", here.parent / "deep/frontier.cpp"])
    return {p.name: file_digest(p) for p in paths}


def shard(args):
    dest, plan, i, model, binary = args
    name = plan["domain"]
    path = dest / f"{i}.jsonl.gz"
    receipt = dest / f"{i}.json"
    if receipt.exists():
        saved = load(receipt)
        if (saved["plan"] != digest(plan) or saved["sha256"] != file_digest(path)
                or saved["index"] != i or saved["n"] != plan["size"]):
            raise IntegrityError("shard changed")
        return i, saved["correct"]
    seed = int(digest([name, plan["seed"], i])[:16], 16)
    if name == "mag":
        rows = mag_rows(seed, plan["size"])
    else:
        from .short import list_rows
        rows = list_rows(seed, plan["size"], model, binary)
    stats = dict(index=i, seed=seed, n=0, accepted=0, correct=0, steps=0, plan=digest(plan))
    with gzip.open(path.with_suffix(".tmp"), "wt", compresslevel=2) as stream:
        for row in rows:
            stats["n"] += 1
            stats["accepted"] += int(row[1] is not None)
            stats["correct"] += int(row[2])
            stats["steps"] += row[3]
            stream.write(json.dumps(row, separators=(",", ":"))+"\n")
    if stats["n"] != plan["size"]:
        raise IntegrityError("short shard")
    path.with_suffix(".tmp").replace(path)
    dump(receipt, dict(stats, sha256=file_digest(path)))
    return i, stats["correct"]


def study(previous, dest, domain, workers, shards, size, seed, model=None):
    if min(workers, shards, size) <= 0 or size > 10000:
        raise ValueError("invalid study size")
    protocol(previous / "data", previous / "refs", previous / "out")
    pin = pins(domain)
    data = previous / "data"
    seals = load(data / "seals.json")
    plan = dict(domain=domain, shards=shards, size=size, seed=seed, parent=digest(seals),
                source=files(domain), judge=pin.commit, model=file_digest(model) if model else None)
    dest.mkdir(exist_ok=True, parents=True)
    if (dest / "plan.json").exists():
        if load(dest / "plan.json") != plan:
            raise IntegrityError("refusing to mix different experiments")
    else:
        dump(dest / "plan.json", plan)
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as work:
        binary = None
        if domain == "nnps":
            from .short import build
            binary = build(Path(work) / "batch")
        with ProcessPoolExecutor(workers) as pool:
            jobs = ((dest, plan, i, model, binary) for i in range(shards))
            for i, correct in pool.map(shard, jobs):
                print(domain, i, correct, flush=True)
    pin.check()
    if plan["source"] != files(domain) or (model and file_digest(model) != plan["model"]):
        raise IntegrityError("source changed")
    used = set(checked(data, "reserved.json", seals)[domain])
    for i in range(load(data / "plan.json")["seeds"]):
        for row in load(previous / f"out/{i}/candidate/history.json"):
            used.add(row[domain]["practice"])
    if model:
        used.update(load(model)["used"])
    result = summarize(dest, plan, used)
    dump(dest / "summary.json", result)
    print(json.dumps(result["totals"]), flush=True)


def summarize(dest, plan, used):
    receipts = []
    for i in range(plan["shards"]):
        receipt = load(dest / f"{i}.json")
        path = dest / f"{i}.jsonl.gz"
        if (receipt["sha256"] != file_digest(path) or receipt["plan"] != digest(plan)
                or receipt["index"] != i or receipt["n"] != plan["size"]):
            raise IntegrityError("invalid receipt")
        n = solved = correct = steps = 0
        with gzip.open(path, "rt") as stream:
            for line in stream:
                key, answer, good, cost = json.loads(line)
                if key in used or type(good) is not bool or (good and answer is None):
                    raise IntegrityError("duplicate task or invalid verdict")
                used.add(key)
                n += 1
                solved += int(answer is not None)
                correct += good
                steps += cost
        if [n, solved, correct, steps] != [receipt[k] for k in ("n", "accepted", "correct", "steps")]:
            raise IntegrityError("incorrect shard totals")
        receipts.append(receipt)
    totals = {k: sum(r[k] for r in receipts) for k in ("n", "accepted", "correct", "steps")}
    return dict(plan=plan, receipts=receipts, totals=totals)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("previous", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("domain", choices=["mag", "nnps"])
    for k, v in dict(workers=6, shards=100, size=5000, seed=934782).items():
        p.add_argument("--"+k, type=int, default=v)
    p.add_argument("--model", type=Path)
    a = p.parse_args()
    if (a.domain == "nnps") != bool(a.model):
        p.error("only nnps requires --model")
    study(**vars(a))
