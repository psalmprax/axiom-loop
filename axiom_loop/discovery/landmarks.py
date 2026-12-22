"""Measure the value of teacher-provided intermediate states. No promotion rights."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from ..core import IntegrityError, digest
from ..domains import nnps
from ..research import stress, verify
from ..research.cohort import dump, load
from ..synthesis.scale import pins
from . import programs

REPORTS = Path(__file__).resolve().parents[2] / "runs" / "discovery"
SEEDS = (371487, 596013, 842617)
# Number of final-output batches, then the successive program boundaries.
ARMS = {"plain": (0, (25,)), "conflict": (0, (25,)), "extra5": (1, (25,)), "middle": (0, (12, 25)),
        "extra20": (4, (25,)), "five_parts": (0, (5, 10, 15, 20, 25))}


def require(condition, message):
    if not condition:
        raise IntegrityError(message)


def outputs(program, xs):
    dsl, _ = nnps._import()
    result = [dsl.run(program, x) for x in xs]
    require(result == [verify.execute(program, x) for x in xs], "interpreter disagreement")
    return result


def historical(data):
    """Reproduce the 150-case diagnostic with the original, independent probe seeds."""
    summary = dict(n=0, matched=0, original=0, changed=0, failed={str(k): 0 for k in (1, 5, 16, 64)})
    keys = {nnps.key(t) for _, t, _, _ in data}
    sources = {tuple(t["hidden"]["prog"]) for _, t, _, _ in data}
    require(len(keys) == len(sources) == len(data), "duplicate case or source")
    for name in ("advice", "advice-replication", "advice-confirmation"):
        report = load(REPORTS / f"{name}.json")
        old, seed = report["long25"], report["seed"]
        rng, used = random.Random(seed+4), set()
        tasks = [stress.shifted("nnps", 25, rng, used) for _ in range(old["n"])]
        require(digest(tasks) == old["tasks"] and digest(old["rows"]) == old["predictions"],
                "source trial changed")
        for i, (t, row) in enumerate(zip(tasks, old["rows"], strict=True)):
            require(nnps.key(t) not in keys and tuple(t["hidden"]["prog"]) not in sources,
                    "historical overlap")
            summary["n"] += 1
            _, p, ok = row["plain"]
            summary["changed"] += any(r[1] != p for r in row.values())
            require(bool(p and nnps.truth(t, [*p, nnps.END])) == ok, "original verdict changed")
            if p is None:
                continue
            require(programs.checked(p, [t], 25), "bad archived program")
            summary["matched"] += 1
            summary["original"] += ok
            dsl, _ = nnps._import()
            xs = dsl.sample_inputs(random.Random(833931+seed+i), n_ex=64)
            require(all(x not in t["ins"]+t["hidden"]["gen_ins"] for x in xs), "probe overlap")
            got, want = outputs(p, xs), outputs(t["hidden"]["prog"], xs)
            for k in summary["failed"]:
                summary["failed"][k] += got[:int(k)] != want[:int(k)]
    return summary


def cases(n):
    """The evaluator alone holds source programs, audit inputs and answers."""
    seen = set()
    for seed in SEEDS:
        rng = random.Random(seed)
        for i in range(n):
            task = stress.shifted("nnps", 25, rng, seen)
            source = task["hidden"]["prog"]
            dsl, _ = nnps._import()
            probes = random.Random(digest([seed, i, "labels"]))
            used = task["ins"] + task["hidden"]["gen_ins"]
            # Reserve the first 20 probes for teaching and the rest for evaluation.
            xs = dsl.sample_inputs(probes, n_ex=84)
            require(len(set(map(tuple, xs))) == 84 and not any(x in used for x in xs),
                    "teaching or audit input collision")
            labels = outputs(source, xs[:20])
            require(None not in labels, "teacher overflow in a training batch")
            extra = [dict(ins=xs[j:j+5], outs=labels[j:j+5]) for j in range(0, 20, 5)]
            yield seed, task, extra, xs[20:]


def stages(task, extra, arm):
    """Teacher constructs an explicit specification with no code or test rows."""
    count, cuts = ARMS[arm]
    steps = []
    xs, start = task["ins"], 0
    for end in cuts:
        ys = task["outs"] if end == 25 else outputs(task["hidden"]["prog"][:end], task["ins"])
        # The native frontier uses the last batch for scoring and all batches for acceptance.
        steps.append((end-start, [*extra[:count], dict(ins=xs, outs=ys)]))
        xs, start = ys, end
    return steps


def search(job):
    """Receive one treatment only. Budget is split equally across subproblems."""
    binary, ops, steps, budget = job
    parts, work = [], []
    for length, examples in steps:
        if all(t["ins"] == t["outs"] for t in examples):
            parts.append([])
            continue
        for mode in range(3):
            p, counters = programs.search(binary, examples, ops, length, budget//len(steps), mode=mode)
            work.append(counters["steps"])
            if p:
                parts.append(p)
                break
        else:
            return dict(parts=None, work=work)
    return dict(parts=parts, work=work)


def score(prediction, steps, task, probes, budget):
    parts, work = prediction["parts"], prediction["work"]
    require(len(work) <= 3*len(steps) and all(type(k) is int and 0 <= k <= budget//len(steps)
                                              for k in work), "invalid step count")
    result = dict(matched=False, original=False, strict=False)
    if parts is None:
        require(len(work) >= 3, "missing failed search")
        return result
    require(len(parts) == len(steps), "missing part")
    answer = []
    for p, (length, examples) in zip(parts, steps, strict=True):
        if p == []:
            require(all(t["ins"] == t["outs"] for t in examples), "wrong identity")
        else:
            require(programs.checked(p, examples, length), "incorrect part")
        answer.extend(p)
    require(programs.checked(answer, [task], 25), "incorrect composition")
    original = nnps.truth(task, [*answer, nnps.END])
    correct = outputs(answer, probes) == outputs(task["hidden"]["prog"], probes)
    return dict(matched=True, original=original, strict=original and correct)


def evaluate(data, rows, budget):
    totals = {a: dict(matched=0, original=0, strict=0, work=0, wins=0, losses=0) for a in ARMS}
    for (_, task, extra, probes), row in zip(data, rows, strict=True):
        require(set(row) == set(ARMS), "wrong treatments")
        verdicts = {}
        for arm in ARMS:
            outcome = score(row[arm], stages(task, extra, arm), task, probes, budget)
            verdicts[arm] = outcome["strict"]
            for name, value in outcome.items():
                totals[arm][name] += value
            totals[arm]["work"] += sum(row[arm]["work"])
        for arm, ok in verdicts.items():
            totals[arm]["wins"] += ok and not verdicts["plain"]
            totals[arm]["losses"] += verdicts["plain"] and not ok
    return totals


def divergence(data, rows):
    """Locate first disagreement on hidden inputs, after proposals are frozen."""
    counts = {k: dict(matched=0, strict=0) for k in ("1", "2", "3", "4", "5", "none")}
    for (_, task, _, probes), row in zip(data, rows, strict=True):
        parts = row["five_parts"]["parts"]
        if parts is None:
            continue
        xs = task["hidden"]["gen_ins"] + probes
        answer, first = [], "none"
        for i, part in enumerate(parts, 1):
            answer.extend(part)
            same = outputs(answer, xs) == outputs(task["hidden"]["prog"][:5*i], xs)
            if not same and first == "none":
                first = str(i)
        counts[first]["matched"] += 1
        counts[first]["strict"] += same
    return counts


def study(dest, n=50, budget=600000, workers=4):
    if dest.exists() or not 1 <= n <= 1000 or not 500 <= budget <= 6000000 or workers < 1:
        raise ValueError("use a new path and valid trial sizes")
    pin = pins("nnps")
    data = list(cases(n))
    ops = load(REPORTS / "operators.json")["ops"]
    with TemporaryDirectory() as work:
        binary = programs.build(Path(work) / "solve")
        pruned = programs.build(Path(work) / "pruned", prune_conflicts=True)
        jobs = [(pruned if arm == "conflict" else binary, ops, stages(task, extra, arm), budget)
                for _, task, extra, _ in data for arm in ARMS]
        with ProcessPoolExecutor(workers) as pool:
            predictions = pool.map(search, jobs)
            rows = [{a: next(predictions) for a in ARMS} for _ in data]
    summary = evaluate(data, rows, budget)
    per_seed = [evaluate(data[i:i+n], rows[i:i+n], budget) for i in range(0, len(data), n)]
    report = dict(seeds=SEEDS, by_seed=per_seed, per_seed=n, budget_per_mode=budget, arms=ARMS,
                  project=pin.commit, operators=digest(ops), tasks=digest(data),
                  predictions=digest(rows), summary=summary, historical=historical(data),
                  divergence=divergence(data, rows), rows=rows)
    pin.check()
    dump(dest, report)
    return summary


def audit(path):
    pin = pins("nnps")
    report = load(path)
    require(report["project"] == pin.commit and report["seeds"] == list(SEEDS)
            and digest(report["arms"]) == digest(ARMS)
            and report["operators"] == digest(load(REPORTS / "operators.json")["ops"]),
            "protocol changed")
    require(1 <= report["per_seed"] <= 1000 and 500 <= report["budget_per_mode"] <= 6000000,
            "invalid protocol limits")
    data = list(cases(report["per_seed"]))
    require(digest(data) == report["tasks"] and digest(report["rows"]) == report["predictions"],
            "tasks or predictions changed")
    n, budget = report["per_seed"], report["budget_per_mode"]
    result = evaluate(data, report["rows"], budget)
    require(report["by_seed"] == [evaluate(data[i:i+n], report["rows"][i:i+n], budget)
                                  for i in range(0, len(data), n)], "seed result changed")
    require(result == report["summary"] and historical(data) == report["historical"]
            and divergence(data, report["rows"]) == report["divergence"], "result changed")
    pin.check()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    print(audit(args.path) if args.audit else study(args.path, workers=args.workers))
