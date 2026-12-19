"""Audit two disjoint million-task runs and the matched program control."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path

from ..core import digest, file_digest, IntegrityError
from ..domains import nnps, maggrav as mag
from ..research import verify
from ..research.cohort import load
from . import branch, scale


def check(condition, message):
    if not condition:
        raise IntegrityError(message)


def replay(args):
    folder, record, domain, n = args
    count = min(n, record["n"])
    tasks = (nnps.make_tasks(record["seed"], count) if domain == "nnps"
             else scale.law_draws(record["seed"], count))
    mod = nnps if domain == "nnps" else mag
    with gzip.open(folder / f"{record['index']}.jsonl.gz", "rt") as stream:
        for task in tasks:
            key, answer, good, _ = json.loads(next(stream))
            check(key == mod.key(task), "task regeneration failed")
            if answer is not None:
                check(verify.checker(domain, task)(answer) and verify.replay(domain, task, answer),
                      "invalid recorded answer")
            check(bool(answer and mod.truth(task, answer)) == good, "hidden verdict changed")
    return count


def paired(old, new, n):
    counts = dict(wins=0, losses=0, ties=0)
    for i in range(n):
        with gzip.open(old / f"{i}.jsonl.gz", "rt") as a, gzip.open(new / f"{i}.jsonl.gz", "rt") as b:
            for x, y in zip(a, b, strict=True):
                left, right = json.loads(x), json.loads(y)
                check(left[0] == right[0], "control cohort differs")
                counts["ties" if left[2] == right[2] else "wins" if right[2] else "losses"] += 1
    return counts


def audit(root, workers=4, sample=10):
    if sample < 0:
        raise ValueError("use a nonnegative sample")
    policy = load(root / "policy.json")
    check(policy["code"] == file_digest(Path(branch.__file__)), "conditional source changed")
    check(digest(policy["tree"]) == policy["history"][-1]["program"], "conditional tree changed")
    parent = load(root / "model.json")["source"]
    check(policy["source"] == parent, "conditional parent mismatch")
    used = set(load(root / "weighted.json")["used"])
    used.update(policy["used"])
    trained = file_digest(root / "model.json")
    check(load(root / "weighted.json")["meta"]["parent"] == trained, "wrong precursor")
    report = {"models": {name: file_digest(root / name)
                         for name in ("model.json", "policy.json", "weighted.json")}}
    plans = {}
    jobs = []
    for name in ("nnps", "mag", "weighted", "laws2", "control"):
        folder = root / name
        plan = load(folder / "plan.json")
        plans[name] = plan
        check(plan["parent"] == parent, "parent mismatch")
        check(plan["shards"] > 0 and 0 < plan["size"] <= 10000, "invalid dimensions")
        d = "mag" if name in ("mag", "laws2") else "nnps"
        expected = file_digest(root / "weighted.json") if name == "weighted" else trained
        check(plan["model"] == (None if d == "mag" else expected), "model mismatch")
        check(plan["domain"] == d and plan["source"] == scale.files(d), "source mismatch")
        check(plan["judge"] == scale.pins(d).commit, "project mismatch")
        summary = scale.summarize(folder, plan, set() if name == "control" else used)
        check(load(folder / "summary.json") == summary, "summary changed")
        for r in summary["receipts"]:
            check(r["seed"] == int(digest([d, plan["seed"], r["index"]])[:16], 16), "seed mismatch")
            if sample:
                jobs.append((folder, r, d, sample))
        report[name] = dict(summary["totals"], summary=file_digest(folder / "summary.json"))
    for left, right in (("nnps", "mag"), ("weighted", "laws2"), ("control", "weighted")):
        check(all(plans[left][k] == plans[right][k] for k in ("seed", "shards", "size")),
              "inconsistent cohort plan")
    paired_result = paired(root / "control", root / "weighted", plan["shards"])
    check(sum(paired_result.values()) == report["weighted"]["n"] == report["control"]["n"],
          "wrong number of paired tasks")
    report["paired"] = paired_result
    with ProcessPoolExecutor(workers) as pool:
        report["regenerated"] = sum(pool.map(replay, jobs))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--sample", type=int, default=10, help="first N rows of each shard, 5000 for full replay")
    p.add_argument("--expected", type=Path, help="compare model and result hashes to a published report")
    args = p.parse_args()
    report = audit(args.root, args.workers, args.sample)
    if args.expected:
        reference = load(args.expected)
        for key in ("models", "nnps", "mag", "control", "weighted", "laws2", "paired"):
            check(report[key] == reference[key], f"{key} differs from published report")
    print(json.dumps(report, indent=2))
