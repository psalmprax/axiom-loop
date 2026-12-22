"""Recompute paired scores and require exactly one retry per original failure."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from . import memory, rsi
from .core import IntegrityError, digest, file_digest
from .deep.study import source_id
from .research import cohort, evaluate, run, train, verify


def check_retries(domain, tasks, base, extra):
    """Check that the extended pass never replaces a judge-accepted result."""
    expected = [i for i, row in enumerate(base) if row[1] is None]
    if len(tasks) != len(base) or [trial[0] for trial in extra] != expected:
        raise IntegrityError("inconsistent retry set")
    stats = {"retried": len(extra), "accepted": 0, "correct": 0, "work": {}}
    for i, answer, correct, work in extra:
        if domain == "nnps":
            if set(work) != {"transitions"} or not 1 <= work["transitions"] <= 500000:
                raise IntegrityError("invalid native accounting")
        elif set(work) != {"index_queries", "training_checks"}:
            raise IntegrityError("invalid catalogue accounting")
        for key, steps in work.items():
            if type(steps) is not int or steps < 0:
                raise IntegrityError("invalid work counter")
            stats["work"][key] = stats["work"].get(key, 0) + steps
        if answer is not None:
            if not (verify.checker(domain, tasks[i])(answer) and verify.replay(domain, tasks[i], answer)):
                raise IntegrityError("invalid retry answer")
            stats["accepted"] += 1
        if correct is not bool(answer and rsi.DOMAINS[domain].truth(tasks[i], answer)):
            raise IntegrityError("incorrect hidden verdict")
        stats["correct"] += correct
    return stats


def replay_seed(args):
    parent, data, refs, out, retries, record = args
    i = record["seed"]
    seals = cohort.load(data / "seals.json")
    plan = cohort.checked(data, "plan.json", seals)
    result, manifest = run.verify_result(data, out, i)
    original = out / str(i)
    snapshot = parent / "models" / plan["parent"]["weights"] / memory.FILE
    if file_digest(snapshot) != plan["snapshot"] or result["decision"]["status"] != "certified":
        raise IntegrityError("changed source or uncertified candidate")
    train.restore(cohort.load(snapshot), original / "candidate", manifest)
    reference = cohort.checked(refs, f"reference-{i}.json", cohort.load(refs / "seals.json"))
    evidence = cohort.load(original / "evidence.json")
    raw = cohort.load(original / "raw.json")
    if (reference["cohort"] != digest(seals) or reference["test"] != raw["reference"]
            or reference["gate"] != evidence["reference"]):
        raise IntegrityError("reference mismatch")
    tasks = cohort.checked(data, f"test-{i}.json", seals)
    paired = evaluate.compare(tasks, raw["candidate"], raw["reference"], plan["budget"])
    if paired != result["paired"]:
        raise IntegrityError("baseline changed")
    path = retries / f"{i}.json"
    if file_digest(path) != record["sha256"]:
        raise IntegrityError("retry log changed")
    extra = cohort.load(path)
    if extra["seed"] != i or extra["original"] != result["raw_sha256"] or extra["domains"] != record["domains"]:
        raise IntegrityError("retry origin mismatch")
    totals = {}
    for d in rsi.DOMAINS:
        stats = check_retries(d, tasks[d], raw["candidate"][d], extra["extra"][d])
        expected = dict(record["domains"][d])
        expected.pop("seconds")
        if stats != expected:
            raise IntegrityError("retry statistics changed")
        totals[d] = stats
    return totals


def audit(parent, data, refs, out, retries, workers=4):
    run.protocol(data, refs, out)
    _, _, used, _, records = cohort.baseline(parent)
    summary = run.summarize(data, out)
    plan = summary["plan"]
    report = cohort.load(retries / "comparison.json")
    if plan["ledger"] != records[-1]["hash"] or report["source"] != source_id():
        raise IntegrityError("source mismatch")
    if [r["seed"] for r in report["seeds"]] != list(range(plan["seeds"])):
        raise IntegrityError("incorrect seeds")
    seals = cohort.load(data / "seals.json")
    reserved = {d: set(v) for d, v in cohort.checked(data, "reserved.json", seals).items()}
    for i in range(plan["seeds"]):
        for part, count in (("train", 2*plan["generations"]), ("dev", 40),
                            ("gate", plan["gate"]), ("test", plan["tests"])):
            tasks = cohort.checked(data, f"{part}-{i}.json", seals)
            for d, mod in rsi.DOMAINS.items():
                if len(tasks[d]) != count:
                    raise IntegrityError("shard length")
                for t in tasks[d]:
                    key = mod.novel_key(t)
                    if key not in reserved[d] or key in used[d]:
                        raise IntegrityError("duplicate or unreserved task")
                    if part in ("train", "dev") and "hidden" in t:
                        raise IntegrityError("label leak")
                    used[d].add(key)
        history = cohort.load(out / str(i) / "candidate/history.json")
        if len(history) != plan["generations"] or any(
                row[d]["practice"] in reserved[d] for row in history for d in reserved):
            raise IntegrityError("practice collision or length mismatch")
    with ProcessPoolExecutor(workers) as pool:
        trials = list(pool.map(replay_seed, [(parent, data, refs, out, retries, r) for r in report["seeds"]]))
    for d in rsi.DOMAINS:
        base = summary["after_gate"]["controller"][d]
        keys = sorted({key for t in trials for key in t[d]["work"]})
        if report["summary"][d] != {
            "n": base["n"], "base": base["correct"], "base_accepted": base["solved"],
            "accepted": base["solved"] + sum(t[d]["accepted"] for t in trials),
            "correct": base["correct"] + sum(t[d]["correct"] for t in trials),
            "extra_work": {k: sum(t[d]["work"].get(k, 0) for t in trials) for k in keys},
        }:
            raise IntegrityError("aggregate mismatch")
    return report["summary"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("parent", "data", "refs", "out", "retries"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--workers", type=int, default=4)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2))
