"""Paired deep-search and recursive-search evaluation on fresh long tasks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory

from .. import rsi
from ..core import IntegrityError, digest, file_digest
from ..deep import programs, study
from ..domains import nnps
from ..research import run, stress, verify
from ..research.cohort import checked, dump, load
from . import operators
from .evolve import expand


def build(path):
    here = Path(__file__).parent
    original = (here.parent / "deep/frontier.cpp").read_text()
    if original.count("\nint main()") != 1:
        raise IntegrityError("changed frontier entry point")
    unit = original.split("\nint main()")[0] + (here / "population.cpp").read_text()
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-O3",
                    "-x", "c++", "-", "-o", str(path)], text=True, input=unit, timeout=90, check=True)
    return path.resolve()


def population(binary, task, ops, seed, rounds=96):
    units = [expand(ops, (i+nnps.END,)) for i in range(len(ops))]
    if len(units) > 256 or any(len(p)>5 for p in units) or not 1 <= rounds <= 160:
        raise ValueError("invalid population limits")
    args = [seed, rounds, len(units), *("".join(chr(97+k) for k in p) for p in units)]
    for key in ("ins", "outs"):
        if len(task[key]) != 5:
            raise ValueError("need exactly five visible examples")
        for seq in task[key]:
            if len(seq) > 12 or any(type(x) is not int or abs(x) > 10**9 for x in seq):
                raise ValueError("invalid input list")
            args.extend((len(seq), *seq))
    response = subprocess.run([str(binary)], input=" ".join(map(str, args))+"\n", text=True,
                              capture_output=True, timeout=40, check=True)
    attempts, steps, *p = map(int, response.stdout.split())
    if not 1 <= attempts <= 3600*rounds or not 1 <= steps <= attempts*125:
        raise IntegrityError("invalid work report")
    answer = (*p, nnps.END) if p else None
    if answer and not (verify.replay("nnps", task, answer) and nnps.verify(task, p)):
        raise IntegrityError("incorrect population result")
    return answer, dict(attempts=attempts, transitions=steps)


def execute(binary, d, task, ops, seed):
    if d == "nnps":
        answer, work = population(binary, task, ops, seed)
        return answer, (), work
    if d != "mag":
        raise ValueError(d)
    return operators.search(task)


def setup(root, model_path, frontier, population_path):
    global model, budget, ops, original, extra
    run.protocol(root / "data", root / "refs", root / "out")
    model, budget = run.selected(root / "parent", root / "data", root / "out", 0)
    ops = load(model_path)["operators"]
    original = frontier
    extra = population_path


def score(args):
    d, task, seed = args
    mod = rsi.DOMAINS[d]
    visible = {k: v for k, v in task.items() if k != "hidden"}
    _, prior, base_work = study.solve(original, model, budget, d, visible, True)
    if prior:
        answer, code, work = prior, (), {}
    else:
        answer, code, work = execute(extra, d, visible, ops, seed)
    good = bool(answer and mod.truth(task, answer))
    return dict(key=mod.novel_key(task), answer=answer, recovered=bool(answer and not prior),
                previous=bool(prior), correct=good, operator=code, base_work=base_work, work=work)


def compare(root, model_path, dest, workers, n, seed):
    if dest.exists() or n < 1:
        raise ValueError("choose a new path and positive cohort")
    run.protocol(root / "data", root / "refs", root / "out")
    seals = load(root / "data/seals.json")
    reserved = checked(root / "data", "reserved.json", seals)
    plan = checked(root / "data", "plan.json", seals)
    if load(model_path)["source"] != digest(seals):
        raise IntegrityError("wrong operator archive")
    rows = []
    rng = random.Random(seed)
    for d, length in (("nnps", 25), ("mag", 31)):
        seen = set(reserved[d])
        for i in range(plan["seeds"]):
            seen.update(t[d]["practice"] for t in load(root / f"out/{i}/candidate/history.json"))
        for j in range(n):
            task = stress.shifted(d, length, rng, seen)
            rows.append((d, task, seed+j))
    report = dict(seed=seed, n=n, controller_seed=0, model=file_digest(model_path),
                  tasks=digest(rows), base=study.source_id(), domains={})
    with TemporaryDirectory() as work:
        args = root, model_path, programs.build(Path(work)/"old"), build(Path(work)/"new")
        with ProcessPoolExecutor(workers, initializer=setup, initargs=args) as pool:
            results = list(pool.map(score, rows))
    for d, part in zip(("nnps", "mag"), (results[:n], results[n:])):
        report["domains"][d] = dict(rows=part, previous=sum(r["previous"] and r["correct"] for r in part),
                                    correct=sum(r["correct"] for r in part),
                                    accepted=sum(bool(r["answer"]) for r in part))
        print(d, {k: v for k, v in report["domains"][d].items() if k != "rows"}, flush=True)
    dump(dest, report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "model_path", "dest"):
        p.add_argument(key, type=Path)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--seed", type=int, default=7691032)
    p.add_argument("--n", type=int, default=50)
    compare(**vars(p.parse_args()))
