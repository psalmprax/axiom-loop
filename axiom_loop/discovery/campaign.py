"""Resumable, adaptive search over bounded conditional program libraries."""
import argparse
from collections import Counter
import math
from pathlib import Path
import random

from ..core import IntegrityError, Ledger, digest, file_digest
from ..domains import nnps
from ..research import verify
from ..research.cohort import dump, load
from ..synthesis import branch, evolve, scale

ARMS = ("frequency", "compression", "coverage", "short")
LIMIT = 64


def bucket(p):
    # The structural holdout excludes entire source programs, across all generations.
    return int(digest(list(p))[:8], 16) % 10 == 0


def draw(seed, n, used, level=0, split=False, reserve=False):
    rng = random.Random(seed)
    dsl, _ = nnps._import()
    result = []
    for _ in range(500*n):
        p, x, y = dsl.make_task(rng, "idiom")
        if split and bucket(p) != reserve:
            continue
        if level and len(p) != level and rng.random() < .9:
            continue
        t = dict(ins=x, outs=y, feat=list(dsl.features(x, y)))
        key = nnps.key(t)
        if key in used:
            continue
        used.add(key)
        if not verify.replay("nnps", t, [*p, nnps.END]):
            raise IntegrityError("inconsistent teaching program")
        result.append((t, p))
        if len(result) == n:
            return result
    raise RuntimeError("curriculum sampler exhausted")


def nodes(tree, path=()):
    if "try" in tree:
        yield path, tree
    else:
        for edge in ("yes", "no"):
            yield from nodes(tree[edge], (*path, edge))


def route(tree, features):
    path = []
    while "try" not in tree:
        if len(path) >= 10:
            raise ValueError("depth limit")
        direction = "yes" if features[tree["feature"]] == tree["equals"] else "no"
        path.append(direction)
        tree = tree[direction]
    return tuple(path)


def replace(tree, path, leaf):
    if not path:
        return leaf
    edge = path[0]
    return {**tree, edge: replace(tree[edge], path[1:], leaf)}


def choose(history):
    counts, gain = Counter(), Counter()
    for r in history:
        counts[r["arm"]] += 1
        gain[r["arm"]] += r["reward"]
    for a in ARMS:
        if not counts[a]:
            return a
    return max(ARMS, key=lambda a: gain[a]/counts[a] + math.sqrt(2*math.log(len(history))/counts[a]))


def library(rows, arm, ops, fallback=()):
    counts = Counter(tuple(p) for _, p in rows)
    def score(p):
        weight = counts[p]
        if arm == "short":
            weight /= len(p)**.75
        elif arm == "compression":
            weight *= len(p)/len(evolve.encode(ops, p))
        elif arm == "coverage":
            weight = math.sqrt(weight)*len(p)**.35
        return -weight, len(p), p
    ranked = sorted(counts, key=score)
    ranked = list(dict.fromkeys(ranked + list(map(tuple, fallback))))[:LIMIT]
    quality = sum(counts[p]*(2*LIMIT-i) for i, p in enumerate(ranked))
    return {"try": list(map(list, ranked))}, quality


def mutate(tree, dataset, arm, ops, rng):
    groups = {path: [] for path, _ in nodes(tree)}
    for f, p in dataset:
        groups[route(tree, f)].append((f, p))
    options = [(path, leaf) for path, leaf in nodes(tree)
               if len(path) < 9 and len(groups[path]) >= 72]
    if not options:
        return tree
    path, leaf = rng.choices(options, weights=[len(groups[p]) for p, _ in options])[0]
    rows = groups[path]
    best, quality = library(rows, arm, ops, leaf["try"])
    for f in rng.sample(range(15), 6):
        for v in sorted({x[f] for x, _ in rows}):
            left, right = branch.partition(rows, f, v)
            if min(len(left), len(right)) < 24:
                continue
            yes, a = library(left, arm, ops, leaf["try"])
            no, b = library(right, arm, ops, leaf["try"])
            if a+b > quality:
                best = {"feature": f, "equals": v, "yes": yes, "no": no}
                quality = a+b
    return replace(tree, path, best)


def assess(tree, rows, audit_seed=None):
    rng = random.Random(audit_seed)
    dsl, _ = nnps._import()
    solved = correct = cost = 0
    misses = Counter()
    for task, source in rows:
        checks = dsl.sample_inputs(rng) if audit_seed is not None else None
        for p in branch.route(tree, task["feat"]):
            cost += 1
            if nnps.verify(task, p):
                if not verify.replay("nnps", task, [*p, nnps.END]):
                    raise IntegrityError("gate disagreement")
                solved += 1
                if checks is not None:
                    correct += all(dsl.run(source, x) == dsl.run(p, x) for x in checks)
                break
        else:
            misses[len(source)] += 1
    return dict(solved=solved, correct=correct, attempts=cost, missed=dict(misses))


def graph(tree, ops):
    """Content-addressed branch, leaf, composition, primitive and program nodes."""
    store = {}
    def add(kind, args, links=()):
        payload = dict(kind=kind, args=args, links=list(links))
        key = digest(payload)
        store[key] = payload
        return key
    symbols = [add("primitive", k) for k in range(nnps.END)]
    for a, b in ops:
        symbols.append(add("compose", None, [symbols[a], symbols[b]]))
    def visit(node):
        if "try" in node:
            programs = []
            for p in node["try"]:
                code = evolve.encode(ops, p)
                if list(evolve.expand(ops, code)) != p:
                    raise IntegrityError("bad macro expansion")
                programs.append(add("program", None, [symbols[k] for k in code]))
            return add("rank", None, programs)
        return add("branch", [node["feature"], node["equals"]], [visit(node["yes"]), visit(node["no"])])
    return dict(root=visit(tree), nodes=store)


def pointer(folder, generation):
    return folder / f"round-{generation:04}.json"


def run(folder, rounds=100, seed=1631827, batch=128, gate=320, monitor=3000):
    if not 1 <= rounds <= 1000 or not 1 <= batch <= 1024 or not 1 <= gate <= 5000 or monitor < 1:
        raise ValueError("bad campaign limits")
    pin = scale.pins("nnps")
    folder.mkdir(parents=True, exist_ok=True)
    config = dict(seed=seed, batch=batch, gate=gate, monitor=monitor, version=file_digest(Path(__file__)),
                  project=pin.commit, limit=LIMIT)
    log = Ledger(folder / "history.jsonl")
    history = []
    used = set()
    dataset = []
    counts = Counter()
    for t, p in draw(seed, 1000, used, split=True):
        dataset.append((t["feat"], p))
        counts[tuple(p)] += 1
    first = library(dataset, "frequency", [])[0]
    tree, ops = first, []
    for i, record in enumerate(log.records(), 1):
        info = record["payload"]
        if info["config"] != config or info["round"] != i or record["kind"] != "round":
            raise IntegrityError("different experiment")
        file = pointer(folder, i)
        if file_digest(file) != info["file"]:
            raise IntegrityError("changed checkpoint")
        state = load(file)
        tree, ops = state["tree"], state["ops"]
        if set(state["keys"]) & used or len(set(state["keys"])) != batch+gate:
            raise IntegrityError("repeated training task")
        used.update(state["keys"])
        dataset.extend(state["new"])
        counts.update(tuple(p) for _, p in state["new"])
        history.append(info)
    if len(history) > rounds:
        raise ValueError("cannot rewind campaign")
    for step in range(len(history)+1, rounds+1):
        rng = random.Random(digest([seed, step]))
        # Target recent misses, retaining exploration at all five lengths.
        misses = Counter({k: 1 for k in range(1, 6)})
        for prev in history[-5:]:
            misses.update({int(k): v for k, v in prev["retained"]["missed"].items()})
        level = rng.choices(list(misses), weights=list(misses.values()))[0]
        practice = draw(rng.getrandbits(64), batch, used, level, split=True)
        validation = draw(rng.getrandbits(64), gate, used, split=True)
        new = [(t["feat"], p) for t, p in practice]
        dataset.extend(new)
        counts.update(tuple(p) for _, p in new)
        if step == 1 or step % 10 == 0:
            ops = evolve.induce(counts, ops, 3)
        arm = choose(history)
        child = mutate(tree, dataset, arm, ops, rng)
        before, after = (assess(t, validation) for t in (tree, child))
        delta = after["solved"]-before["solved"]
        saved = before["attempts"]-after["attempts"]
        adopt = (delta, saved) > (0, 0)
        if adopt:
            tree = child
        state = dict(tree=tree, ops=ops, new=new, keys=[nnps.key(t) for t, _ in practice+validation])
        file = pointer(folder, step)
        dump(file, state)
        info = dict(round=step, config=config, arm=arm, level=level, before=before, after=after,
                    retained=after if adopt else before, adopted=adopt, file=file_digest(file),
                    reward=max(-1., min(1., (delta+saved/(gate*LIMIT))/math.sqrt(gate))),
                    tree=digest(tree), operators=len(ops))
        pin.check()
        log.append_many([("round", info)], expected_head=log.head)
        history.append(info)
        print(step, arm, level, adopt, delta, flush=True)
    # No hidden result is used to configure later rounds. Recreate monitors after training.
    by_input = draw(seed+201, monitor, used, split=True)
    by_program = draw(seed+202, monitor, used, split=True, reserve=True)
    origins = {tuple(p) for _, p in dataset}
    if any(tuple(p) in origins for _, p in by_program):
        raise IntegrityError("source program overlap")
    checks = []
    for step in sorted({0, 1, 5, rounds, *range(10, rounds+1, 10)}):
        if step > rounds:
            continue
        saved = load(pointer(folder, step))["tree"] if step else first
        checks.append(dict(round=step, general=assess(saved, by_input, seed+301),
                           held_program=assess(saved, by_program, seed+302)))
    knowledge = graph(tree, ops)
    model = dict(tree=tree, ops=ops, graph=knowledge)
    dump(folder / "library.json", model)
    result = dict(config=config, rounds=rounds, accepted=sum(h["adopted"] for h in history),
                  attempts=dict(Counter(h["arm"] for h in history)), curve=checks, ledger=log.verify(),
                  library=file_digest(folder / "library.json"), graph_nodes=len(knowledge["nodes"]),
                  levels=dict(Counter(h["level"] for h in history)), task_keys=digest(sorted(used)),
                  source_programs=len(origins), structural_overlap=0)
    pin.check()
    dump(folder / "result.json", result)
    print(checks[-1], flush=True)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--rounds", type=int, default=100)
    p.add_argument("--seed", type=int, default=1631827)
    run(**vars(p.parse_args()))
