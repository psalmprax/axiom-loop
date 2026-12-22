"""Paired, non-promoting comparison of search orders on fresh, frozen tasks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import random
from tempfile import TemporaryDirectory
from time import perf_counter

from ..core import digest, file_digest, IntegrityError
from ..domains import nnps
from ..research import stress
from ..research.cohort import dump, load
from ..synthesis.scale import pins
from . import adviser, campaign, programs, replay


def summary(rows, cap=None):
    """Truncating at the first match permits scoring shorter prefixes without retries."""
    def passes(row, mode):
        cost, _, correct = row[mode]
        return bool(correct and (cap is None or cost <= cap))

    result = {}
    for mode in adviser.MODES:
        result[mode] = dict(
            correct=sum(passes(r, mode) for r in rows),
            visible=sum(bool(r[mode][1]) and (cap is None or r[mode][0] <= cap) for r in rows),
            work=sum(r[mode][0] if cap is None else min(cap, r[mode][0]) for r in rows),
            wins=sum(passes(r, mode) and not passes(r, "plain") for r in rows),
            losses=sum(passes(r, "plain") and not passes(r, mode) for r in rows))
    return result


def rotate(i):
    modes = adviser.MODES
    j = i % len(modes)
    return modes[j:] + modes[:j]


def short_trial(model, cases, seed):
    dsl, _ = nnps._import()
    rng = random.Random(seed)
    rows = []
    seconds = dict.fromkeys(adviser.MODES, 0.)
    for i, (task, source) in enumerate(cases):
        predictions = {}
        for mode in rotate(i):
            start = perf_counter()
            bank = model.rank(task["feat"], mode)
            p, attempts = adviser.attempt(task, bank)
            seconds[mode] += perf_counter() - start
            predictions[mode] = (attempts, p)
        # Generate the audit examples only after all answers are fixed.
        xs = dsl.sample_inputs(rng)
        truth = [dsl.run(source, x) for x in xs]
        rows.append({m: (k, p, bool(p and [dsl.run(p, x) for x in xs] == truth))
                     for m, (k, p) in predictions.items()})
    return dict(n=len(rows), tasks=digest(cases), predictions=digest(rows), seconds=seconds,
                top16=summary(rows, 16), full=summary(rows))


def _long(args):
    binary, ops, task, budget, orders = args
    row, seconds = {}, {}
    for mode, order in orders.items():
        start = perf_counter()
        ans = programs.solve(binary, task, ops, budget=budget, order=order)
        seconds[mode] = perf_counter() - start
        program = ans["answer"]
        if program and replay.walk(ans["proof"], task["ins"], ops) != (program, task["outs"]):
            raise IntegrityError("advised trace mismatch")
        row[mode] = (sum(w["steps"] for w in ans["work"]), program)
    return row, seconds


def long_trial(model, ops, cases, budget, workers):
    jobs, rows = [], []
    seconds = dict.fromkeys(adviser.MODES, 0.)
    with TemporaryDirectory() as work:
        binary = programs.build(Path(work) / "solve")
        for i, task in enumerate(cases):
            orders = {}
            for mode in rotate(i):
                start = perf_counter()
                orders[mode] = model.first_moves(task["feat"], mode)
                seconds[mode] += perf_counter() - start
            visible = {k: task[k] for k in ("ins", "outs")}
            jobs.append((binary, ops, visible, budget, orders))
        with ProcessPoolExecutor(workers) as pool:
            for task, (answers, times) in zip(cases, pool.map(_long, jobs), strict=True):
                for mode, elapsed in times.items():
                    seconds[mode] += elapsed
                rows.append({m: (k, p, bool(p and nnps.truth(task, [*p, nnps.END])))
                             for m, (k, p) in answers.items()})
    return dict(n=len(rows), tasks=digest(cases), predictions=digest(rows),
                seconds=seconds, full=summary(rows), rows=rows)


def retention(folder, pin, model, used, seed):
    """Hold the final tree constant. Retest earlier procedures on fresh inputs."""
    prefix = adviser.REVIEW_ROUNDS
    early, _, _ = adviser.restore(folder, pin, write_rounds=prefix)
    rng = random.Random(seed)
    cases = []
    for step in range(1, prefix+1):
        for _, p in load(campaign.pointer(folder, step))["new"]:
            task = nnps.dream([*p, nnps.END], rng)
            if task and nnps.key(task) not in used:
                used.add(nnps.key(task))
                cases.append(task)
    changes = {mode: dict(before=0, after=0, gained=0, lost=0) for mode in adviser.MODES}
    for task in cases:
        visible = {k: task[k] for k in ("ins", "outs")}
        for mode, counts in changes.items():
            proposals = [adviser.attempt(visible, net.rank(task["feat"], mode)[:16])[0]
                         for net in (early, model)]
            a, b = [bool(p and nnps.truth(task, [*p, nnps.END])) for p in proposals]
            counts["before"] += a
            counts["after"] += b
            counts["gained"] += b and not a
            counts["lost"] += a and not b
    return dict(prefix=prefix, n=len(cases), tasks=digest(cases), top16=changes)


def trial(folder, dest, seed=7531609, n=3000, long_n=50, budget=600000, workers=3):
    if dest.exists() or min(n, long_n, workers) < 1 or not 100 <= budget <= 6000000:
        raise ValueError("use a new path and valid positive limits")
    pin = pins("nnps")
    start = perf_counter()
    model, ops, used = adviser.restore(folder, pin)
    result = dict(seed=seed, budget_per_mode=budget, workers=workers, memory=model.stats(),
                  restore_seconds=perf_counter()-start, library=file_digest(folder / "library.json"),
                  project=pin.commit, campaign=load(folder / "result.json")["config"],
                  rounds=load(folder / "result.json")["rounds"])
    for j, name in enumerate(("general", "held_program")):
        cases = campaign.draw(seed+j, n, used, split=True, reserve=bool(j))
        result[name] = short_trial(model, cases, seed+j+2)
        print(name, result[name]["full"], flush=True)
    rng = random.Random(seed+4)
    cases = [stress.shifted("nnps", 25, rng, used) for _ in range(long_n)]
    result["long25"] = long_trial(model, ops, cases, budget, workers)
    if result["rounds"] > adviser.REVIEW_ROUNDS:
        result["retention"] = retention(folder, pin, model, used, seed+5)
    pin.check()
    dump(dest, result)
    print("long25", result["long25"]["full"])
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("dest", type=Path)
    for name in ("seed", "n", "long_n", "budget", "workers"):
        p.add_argument("--" + name.replace("_", "-"), type=int, default=argparse.SUPPRESS)
    trial(**vars(p.parse_args()))
