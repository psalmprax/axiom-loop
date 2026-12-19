"""Evolve search rankings and reusable operators on retired, verified predictions."""
import argparse
from collections import Counter
import itertools
import math
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from .. import memory
from ..core import IntegrityError, digest, file_digest
from ..domains import nnps
from ..research import run, verify
from ..research.cohort import baseline, checked, dump, load
from .short import build, predict


def expand(operators, ids):
    """Expand an acyclic dictionary of unary list transformations."""
    library = [(i,) for i in range(nnps.END)]
    for left, right in operators:
        if any(type(x) is not int or not 0 <= x < len(library) for x in (left, right)):
            raise ValueError("forward reference")
        value = library[left] + library[right]
        if len(value) > 25:
            raise ValueError("operator too long")
        library.append(value)
    if any(type(i) is not int or not 0 <= i < len(library) for i in ids):
        raise ValueError("invalid operator")
    return tuple(itertools.chain.from_iterable(library[i] for i in ids))


def encode(operators, p):
    for k, pair in enumerate(operators, nnps.END):
        out = []
        i = 0
        while i < len(p):
            if tuple(p[i:i+2]) == tuple(pair):
                out.append(k)
                i += 2
            else:
                out.append(p[i])
                i += 1
        p = tuple(out)
    return p


def induce(counts, previous, additions=6):
    operators = list(previous)
    for _ in range(additions):
        pairs = Counter()
        for p, n in counts.items():
            seq = encode(operators, p)
            for pair in zip(seq, seq[1:]):
                pairs[pair] += n
        if not pairs:
            break
        pair, n = pairs.most_common(1)[0]
        if n < 4:
            break
        operators.append(pair)
    for p in counts:
        if expand(operators, encode(operators, p)) != p:
            raise IntegrityError("operator changed semantics")
    return operators


def features(counts, operators):
    """Create new candidates by composing previously induced operators."""
    compiled = [expand(operators, (i,)) for i in range(24+len(operators))]
    programs = dict.fromkeys(counts)
    for x, y in itertools.product(compiled, repeat=2):
        if len(x+y) <= 5:
            programs[x+y] = None
    for p in itertools.product(range(24), repeat=3):
        programs[p] = None
    parts = Counter()
    for p, count in counts.items():
        for i in encode(operators, p):
            parts[i] += count
    for p in programs:
        code = encode(operators, p)
        freq = math.log1p(counts[p])
        reuse = sum(math.log1p(parts[i]) for i in code) / len(code)
        yield p, (freq, reuse, len(p), len(code))


def rank(pool, weights, limit):
    def score(p):
        return sum(a*b for a, b in zip(pool[p], weights, strict=True))
    return sorted(pool, key=score, reverse=True)[:limit]


def assess(binary, programs, tasks):
    rows = list(predict(binary, programs, tasks, fallback=False))
    solved = sum(a is not None for a, _, _ in rows)
    effort = sum(w for _, w, _ in rows)
    return solved, -effort


def archive(root, seed, seals, retries):
    result, _ = run.verify_result(root / "data", root / "out", seed)
    tasks = checked(root / "data", f"test-{seed}.json", seals)["nnps"]
    rows = load(root / f"out/{seed}/raw.json")["candidate"]["nnps"]
    path = root / f"retries/{seed}.json"
    if file_digest(path) != retries[seed]["sha256"]:
        raise IntegrityError("retired retry log changed")
    extra = load(path)
    if result["raw_sha256"] != extra["original"]:
        raise IntegrityError("wrong source")
    for j, a, *_ in extra["extra"]["nnps"]:
        if rows[j][1] is not None:
            raise IntegrityError("replaced a success")
        rows[j][1] = a
    for t, row in zip(tasks, rows, strict=True):
        a = row[1]
        if a is None:
            continue
        visible = {k: t[k] for k in ("ins", "outs")}
        if not (verify.replay("nnps", visible, a) and nnps.verify(visible, a[:-1])):
            raise IntegrityError("unverified retired prediction")
        yield tuple(a[:-1])


def fresh(seed, count, used, visible_only):
    tasks = []
    for t in nnps.make_tasks(seed, count):
        key = nnps.key(t)
        if key in used:
            raise IntegrityError("repeated learning task")
        used.add(key)
        if visible_only:
            del t["hidden"]
        tasks.append(t)
    return tasks


def train(root, dest, binary, generations=5, limit=2048, seed=118173):
    run.protocol(root / "data", root / "refs", root / "out")
    _, folder, _, _, _ = baseline(root / "parent")
    seals = load(root / "data/seals.json")
    plan = checked(root / "data", "plan.json", seals)
    if not 1 <= generations <= plan["seeds"] or not 1 <= limit <= 10000:
        raise ValueError("invalid training size")
    retries = load(root / "retries/comparison.json")["seeds"]
    used = set(checked(root / "data", "reserved.json", seals)["nnps"])
    for i in range(plan["seeds"]):
        used.update(row["nnps"]["practice"] for row in load(root / f"out/{i}/candidate/history.json"))
    old = set(used)
    rng = random.Random(seed)
    tasks = fresh(rng.getrandbits(63), 5000, used, False)
    counts = Counter(nnps.to_local(a)[:-1] for _, a in load(folder / memory.FILE)["rows"]["nnps"])
    operators = []
    genome = (1., 0., 0., 0.)
    champion = rank(dict(features(counts, operators)), genome, limit)
    frozen = [champion]
    history = []
    for gen in range(generations):
        for i in range(gen*plan["seeds"]//generations, (gen+1)*plan["seeds"]//generations):
            counts.update(archive(root, i, seals, retries))
        operators = induce(counts, operators)
        pool = dict(features(counts, operators))
        dev = fresh(rng.getrandbits(63), 512, used, True)
        gate = fresh(rng.getrandbits(63), 1024, used, True)
        best = genome
        best_rank = rank(pool, best, limit)
        best_score = assess(binary, best_rank, dev)
        edits = []
        for _ in range(12):
            child = list(best)
            j = rng.choice((1, 2, 3))
            child[j] += rng.choice((-.3, -.1, -.02, .02, .1, .3))
            programs = rank(pool, child, limit)
            score = assess(binary, programs, dev)
            if score > best_score:
                best_score, best_rank, best = score, programs, tuple(child)
                edits.append(best)
        before = assess(binary, champion, gate)
        after = assess(binary, best_rank, gate)
        if after > before:
            champion, genome = best_rank, best
        frozen.append(champion)
        history.append(dict(generation=gen+1, inherited=frozen[-2] == champion, genome=genome,
                            dev_edits=edits, gate_before=before, gate_after=after,
                            operator_count=len(operators), examples=sum(counts.values()),
                            checkpoint=digest(champion)))
        print(gen+1, before, after, genome, flush=True)
    # The monitoring cohort is scored only after every ranking is frozen.
    curve = []
    for bank in frozen:
        scored = list(predict(binary, bank, tasks, fallback=False))
        curve.append(dict(correct=sum(bool(a and nnps.truth(t, a)) for t, (a, _, _) in zip(tasks, scored)),
                          accepted=sum(bool(a) for a, _, _ in scored), work=sum(w for _, w, _ in scored)))
    full = list(dict.fromkeys(champion + rank(pool, genome, len(pool))))
    result = dict(seed=seed, source=digest(seals), budget=limit, operators=operators, history=history,
                  monitor_size=len(tasks), curve=curve, used=sorted(used-old), programs=full)
    dump(dest, result)
    print(curve, len(full))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    a = p.parse_args()
    if a.dest.exists():
        p.error("choose a new model path")
    with TemporaryDirectory() as work:
        train(a.root, a.dest, build(Path(work) / "batch"))
