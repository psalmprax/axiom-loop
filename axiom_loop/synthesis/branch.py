"""Discover conditional search procedures by recursively replacing TRY leaves."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from ..core import digest, file_digest, IntegrityError
from ..domains import nnps
from ..research import run
from ..research.cohort import checked, dump, load
from .evolve import archive, fresh
from .short import build, predict


def route(tree, features):
    node = tree
    for _ in range(12):
        if "try" in node:
            return node["try"]
        test = node["feature"]
        if type(test) is not int or not 0 <= test < 15:
            raise ValueError("invalid branch")
        node = node["yes"] if features[test] == node["equals"] else node["no"]
    raise ValueError("depth limit exceeded")


def leaf(rows, size):
    counts = Counter(p for features, p in rows)
    top = counts.most_common(size)
    # Favor covering more observations and breaking ties with fewer attempts.
    gain = sum(n*(2*size-i) for i, (_, n) in enumerate(top))
    return {"try": [list(p) for p, _ in top]}, gain


def deepen(node, rows, size):
    if "try" not in node:
        left, right = partition(rows, node["feature"], node["equals"])
        return dict(node, yes=deepen(node["yes"], left, size), no=deepen(node["no"], right, size))
    if len(rows) < 128:
        return node
    best, quality = leaf(rows, size)
    for i in range(15):
        for v in sorted({f[i] for f, p in rows}):
            left, right = partition(rows, i, v)
            if min(len(left), len(right)) < 48:
                continue
            yes, a = leaf(left, size)
            no, b = leaf(right, size)
            if a+b > quality:
                best = {"feature": i, "equals": v, "yes": yes, "no": no}
                quality = a+b
    return best


def partition(rows, i, v):
    left, right = [], []
    for row in rows:
        (left if row[0][i] == v else right).append(row)
    return left, right


def assess(tree, binary, tasks, audit):
    groups = defaultdict(list)
    for t in tasks:
        programs = tuple(map(tuple, route(tree, t["feat"])))
        groups[programs].append(t)
    solved = correct = steps = 0
    for programs, rows in groups.items():
        predictions = predict(binary, programs, rows, fallback=False)
        for t, (answer, n, _) in zip(rows, predictions, strict=True):
            steps += n
            solved += bool(answer)
            if audit:
                correct += bool(answer and nnps.truth(t, answer))
    return (solved, -steps) if not audit else dict(correct=correct, accepted=solved, work=steps)


def train(root, dest, binary, size=128, generations=5, seed=827311):
    if dest.exists() or not 1 <= size <= 2048 or not 1 <= generations <= 8:
        raise ValueError("invalid budget or output path")
    run.protocol(root / "data", root / "refs", root / "out")
    seals = load(root / "data/seals.json")
    plan = checked(root / "data", "plan.json", seals)
    retries = load(root / "retries/comparison.json")["seeds"]
    used = set(checked(root / "data", "reserved.json", seals)["nnps"])
    dataset = []
    for i in range(plan["seeds"]):
        used.update(row["nnps"]["practice"] for row in load(root / f"out/{i}/candidate/history.json"))
        features = checked(root / "data", f"test-{i}.json", seals)["nnps"]
        # The archive skips unsolved tasks. Align features using the recorded masks.
        masks = load(root / f"out/{i}/raw.json")["candidate"]["nnps"]
        for j, a, *_ in load(root / f"retries/{i}.json")["extra"]["nnps"]:
            masks[j][1] = a
        feat = (t["feat"] for t, m in zip(features, masks, strict=True) if m[1])
        dataset.extend(zip(feat, archive(root, i, seals, retries), strict=True))
    prior = set(used)
    rng = random.Random(seed)
    monitor = fresh(rng.getrandbits(63), 5000, used, False)
    champion = leaf(dataset, size)[0]
    checkpoints = [champion]
    history = []
    for depth in range(1, generations+1):
        next_tree = deepen(champion, dataset, size)
        gate = fresh(rng.getrandbits(63), 2000, used, True)
        before = assess(champion, binary, gate, False)
        after = assess(next_tree, binary, gate, False)
        if after > before:
            champion = next_tree
        checkpoints.append(champion)
        history.append(dict(depth=depth, gate_before=before, gate_after=after,
                            adopted=after>before, program=digest(champion)))
        print(depth, before, after, flush=True)
    curve = [assess(t, binary, monitor, True) for t in checkpoints]
    if digest(champion) != history[-1]["program"]:
        raise IntegrityError("changed search program")
    report = dict(source=digest(seals), seed=seed, code=file_digest(Path(__file__)),
                  size=size, n=len(monitor), curve=curve, history=history,
                  used=sorted(used-prior), tree=champion)
    print(curve, flush=True)
    dump(dest, report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    a = p.parse_args()
    with TemporaryDirectory() as work:
        train(a.root, a.dest, build(Path(work) / "batch"))
