"""Paired passive and active synthesis, with a separate teaching oracle."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from ..core import digest, file_digest, IntegrityError
from ..domains import nnps
from ..research import stress
from ..research.cohort import load, dump
from ..synthesis.scale import pins
from . import programs


def original(report):
    seed, n = report["seed"], report["n"]
    rng = random.Random(seed)
    tasks = []
    for d, length in (("nnps", 25), ("mag", 31)):
        seen = set()
        for i in range(n):
            tasks.append((d, stress.shifted(d, length, rng, seen), seed+i))
    if digest(tasks) != report["tasks"]:
        raise IntegrityError("changed base draw")
    return [t for _, t, _ in tasks]


def evaluate(args):
    binary, ops, length, task, baseline, seed, budget = args
    dsl, _ = nnps._import()
    source = task["hidden"]["prog"]
    prior = baseline[:-1] if baseline else None
    def oracle(x):
        return dsl.run(source, x)
    result = programs.solve(binary, task, ops, length, prior, oracle, seed, budget=budget)
    def correct(p):
        return bool(p and nnps.truth(task, [*p, nnps.END]))
    result.update(length=length, key=nnps.key(task), prior=correct(prior),
                  passive_correct=correct(result["passive"]), active_correct=correct(result["answer"]))
    if result["passive"] and not result["passive_correct"]:
        result["failures"].append("visible_fit_failed_hidden")
    return result


def probe(base, library, dest, workers=3, larger=12, budget=600000):
    if dest.exists() or larger < 1:
        raise ValueError("use a new path and positive cohort")
    pin = pins("nnps")
    data = load(base)
    ops = load(library)["ops"]
    rng = random.Random(data["seed"]+519)
    cases = [(25, t, r["answer"]) for t, r in zip(original(data)[:data["n"]],
                                                data["domains"]["nnps"]["rows"], strict=True)]
    cases.extend((n, programs.long_task(rng, n), None) for n in (50, 100) for _ in range(larger))
    if len({nnps.key(t) for _, t, _ in cases}) != len(cases):
        raise IntegrityError("duplicate task")
    rows = []
    with TemporaryDirectory() as work:
        binary = programs.build(Path(work) / "solver")
        jobs = [(binary, ops, n, t, p, data["seed"]+j, budget) for j, (n, t, p) in enumerate(cases)]
        with ProcessPoolExecutor(workers) as pool:
            for i, row in enumerate(pool.map(evaluate, jobs)):
                print(i, row["passive_correct"], row["active_correct"], flush=True)
                rows.append(row)
    summary = {}
    for length in (25, 50, 100):
        subset = [r for r in rows if r["length"] == length]
        summary[length] = {k: sum(bool(r[k]) for r in subset)
                           for k in ("prior", "passive", "passive_correct", "answer", "active_correct")}
        summary[length].update(n=len(subset), queries=sum(r["queries"] for r in subset))
    if summary[25]["prior"] != data["domains"]["nnps"]["correct"]:
        raise IntegrityError("baseline changed")
    pin.check()
    dump(dest, dict(seed=data["seed"], base=file_digest(base), library=file_digest(library),
                    budget=budget, cases=digest(cases), summary=summary, rows=rows))
    print(summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("base", "library", "dest"):
        p.add_argument(key, type=Path)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--larger", type=int, default=12)
    p.add_argument("--budget", type=int, default=600000)
    probe(**vars(p.parse_args()))
