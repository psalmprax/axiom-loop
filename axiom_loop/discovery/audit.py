"""Recount sharded experiments, check key separation and replay a deterministic sample."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path

from ..core import digest, file_digest
from ..research.cohort import load
from ..synthesis import scale
from ..synthesis.audit import check, replay
from . import grid, train


def previous(million, retired):
    excluded = set()
    for name in ("nnps", "weighted", "mag", "laws2"):
        folder = million / name
        summary = load(folder / "summary.json")
        for r in summary["receipts"]:
            path = folder / f"{r['index']}.jsonl.gz"
            check(file_digest(path) == r["sha256"], "earlier shard changed")
            with gzip.open(path) as f:
                for line in f:
                    excluded.add(bytes.fromhex(json.loads(line)[0]))
    for filename in ("weighted.json", "policy.json"):
        excluded.update(map(bytes.fromhex, load(million / filename)["used"]))
    for keys in load(retired / "data/reserved.json").values():
        excluded.update(map(bytes.fromhex, keys))
    for i in range(load(retired / "data/plan.json")["seeds"]):
        for row in load(retired / f"out/{i}/candidate/history.json"):
            for name in ("nnps", "mag"):
                if row[name]["practice"]:
                    excluded.add(bytes.fromhex(row[name]["practice"]))
    return excluded


def recount(folder, domain, plan, used, jobs, sample):
    summary = load(folder / "summary.json")
    check(summary["plan"] == plan and len(summary["receipts"]) == plan["shards"], "invalid plan")
    check(plan["domain"] == domain and plan["source"] == (
        grid.sources() if domain == "mag" else scale.files(domain)), "solver changed")
    judge = scale.pins(domain)
    check(judge.commit == plan["judge"], "project changed")
    counts = Counter()
    histogram = Counter()
    for i, receipt in enumerate(summary["receipts"]):
        path = folder / f"{i}.jsonl.gz"
        check(receipt == load(folder / f"{i}.json"), "receipt mismatch")
        check(receipt["index"] == i and file_digest(path) == receipt["sha256"], "shard changed")
        check(receipt["plan"] == digest(plan) and receipt["n"] == plan["size"], "wrong sizes")
        check(receipt["seed"] == int(digest([domain, plan["seed"], i])[:16], 16), "wrong seed")
        n = solved = score = work = 0
        with gzip.open(path) as stream:
            for line in stream:
                key, answer, good, cost = json.loads(line)
                raw = bytes.fromhex(key)
                check(len(raw) == 32 and raw not in used, "repeated task")
                used.add(raw)
                check(type(good) is bool and type(cost) is int and cost >= 0, "bad record")
                if answer is not None:
                    check(type(answer) is list and all(type(k) is int for k in answer), "bad program")
                    if domain == "nnps":
                        check(2 <= len(answer) <= 6 and answer[-1] == 24
                              and all(0 <= k < 24 for k in answer[:-1]), "bad program size")
                    else:
                        check(1 <= len(answer) <= 9 and all(0 <= k <= 5 for k in answer), "bad law")
                elif good:
                    raise ValueError("missing prediction")
                n += 1
                solved += int(answer is not None)
                score += good
                work += cost
                if good:
                    histogram[tuple(answer)] += 1
        stats = dict(n=n, accepted=solved, correct=score, steps=work)
        check(all(receipt[k] == v for k, v in stats.items()), "bad shard total")
        counts.update(stats)
        jobs.append((folder, receipt, domain, sample))
    check(dict(counts) == summary["totals"], "bad aggregate")
    judge.check()
    return dict(counts, programs=len(histogram), top10=sum(n for _, n in histogram.most_common(10)),
                summary=file_digest(folder / "summary.json"))


def audit(root, million=None, retired=None, sample=10, workers=4, expected=None):
    if (million is None) != (retired is None) or sample < 1 or workers < 1:
        raise ValueError("use both history paths together and positive replay limits")
    compact = load(root / "compact.json")
    model = file_digest(root / "compact.json")
    used = set()
    if million is not None:
        full = load(root / "rank.json")
        check(full["meta"]["parent"] == file_digest(million / "model.json"), "wrong training source")
        check(len(full["used"]) == len(set(full["used"])), "duplicate practice")
        used = previous(million, retired)
        used.update(map(bytes.fromhex, full["used"]))
        check(train.compact(full) == compact, "rank differs from training")
        del full
    exclusions = len(used)
    results, jobs = {}, []
    a, b = [load(root / d / "plan.json") for d in ("nnps", "mag")]
    check(a["model"] == model and all(a[k] == b[k] for k in ("seed", "size", "shards")),
          "different experiment")
    if retired:
        check(a["parent"] == digest(load(retired / "data/seals.json")), "wrong retired data")
    for d, plan in (("nnps", a), ("mag", b)):
        results[d] = recount(root / d, d, plan, used, jobs, sample)
    unique = len(used)-exclusions
    del used
    with ProcessPoolExecutor(workers) as pool:
        regenerated = sum(pool.map(replay, jobs))
    total = sum(v["correct"] for v in results.values())
    result = dict(domains=results, seed=a["seed"], rank=model, unique=unique, correct=total,
                  regenerated=regenerated, history_keys=exclusions, training=compact["meta"])
    if expected:
        reference = load(expected)
        for k in ("domains", "seed", "rank", "unique", "correct", "training"):
            check(result[k] == reference[k], f"published {k} changed")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--million", type=Path)
    p.add_argument("--retired", type=Path)
    p.add_argument("--expected", type=Path)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--sample", type=int, default=10)
    print(json.dumps(audit(**vars(p.parse_args())), indent=2))
