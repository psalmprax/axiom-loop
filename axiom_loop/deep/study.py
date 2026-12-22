"""Opt-in second pass. Keep additional work separate from the certified budget."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from .. import rsi
from ..core import IntegrityError, digest, file_digest
from ..research import run, stress
from ..research.cohort import checked, dump, load
from ..solve import context
from . import laws, programs


def source_id():
    return digest({p.name: file_digest(p) for p in Path(__file__).parent.iterdir()
                   if p.suffix in (".py", ".cpp")})


def recover(binary, domain, task, extended):
    if domain == "nnps":
        answer, steps = programs.search(binary, task, length=25 if extended else 5,
                                        transitions=2000000 if extended else 500000)
        if extended and answer is None:
            answer, extra = programs.search(binary, task, width=6144,
                                             transitions=2500000, alternate=True)
            steps += extra
        return answer, {"transitions": steps}
    if domain != "mag":
        raise ValueError(domain)
    answer, probes, checked_count = laws.search(task, 31 if extended else 9)
    return answer, {"index_queries": probes, "training_checks": checked_count}


def solve(binary, controller, budget, domain, task, extended):
    base = controller.solve(domain, task, budget[domain], extended=extended)
    if base.answer:
        return base, base.answer, {}
    answer, work = recover(binary, domain, task, extended)
    return base, answer, work


def shifted(binary, controller, budget, reserved, seed, count, output):
    if count < 1:
        raise ValueError("positive count required")
    if output.exists():
        raise FileExistsError(output)
    rng = random.Random(seed)
    report = {"seed": seed, "source": source_id(), "challenges": []}
    for domain, sizes in (("nnps", (10, 25)), ("mag", (15, 31))):
        mod = rsi.DOMAINS[domain]
        for size in sizes:
            tasks = [stress.shifted(domain, size, rng, reserved[domain]) for _ in range(count)]
            row = {"domain": domain, "planted": size, "digest": digest(tasks), "tasks": count,
                   "base_accepted": 0, "base_correct": 0, "accepted": 0, "correct": 0,
                   "work": {}, "answers": []}
            for t in tasks:
                visible = {k: v for k, v in t.items() if k != "hidden"}
                base, answer, extra = solve(binary, controller, budget, domain, visible, True)
                good = bool(answer and mod.truth(t, answer))
                row["base_accepted"] += bool(base.answer)
                row["base_correct"] += bool(base.answer and good)
                row["accepted"] += bool(answer)
                row["correct"] += good
                for k, v in extra.items():
                    row["work"][k] = row["work"].get(k, 0) + v
                row["answers"].append([answer, good, bool(extra)])
            report["challenges"].append(row)
            print(domain, size, row["base_correct"], row["correct"], count, flush=True)
    if report["source"] != source_id():
        raise IntegrityError("changed deep solver")
    dump(output, report)


def second_pass(args):
    """Reuse the pinned test predictions and run only previously unsolved tasks."""
    data, out, seed, binary, dest = args
    result, _ = run.verify_result(data, out, seed)
    if result["decision"]["status"] != "certified":
        raise IntegrityError("cannot augment a rejected seed")
    tasks = checked(data, f"test-{seed}.json", load(data / "seals.json"))
    raw = load(out / str(seed) / "raw.json")["candidate"]
    row = {"seed": seed, "original": result["raw_sha256"], "extra": {}, "domains": {}}
    for domain, mod in rsi.DOMAINS.items():
        stats = row["domains"][domain] = {"retried": 0, "accepted": 0, "correct": 0, "work": {}}
        trials = row["extra"][domain] = []
        start = perf_counter()
        for i, (t, pred) in enumerate(zip(tasks[domain], raw[domain], strict=True)):
            if pred[1] is not None:
                continue
            visible = {k: v for k, v in t.items() if k != "hidden"}
            answer, extra = recover(binary, domain, visible, False)
            good = bool(answer and mod.truth(t, answer))
            trials.append([i, answer, good, extra])
            stats["retried"] += 1
            stats["accepted"] += bool(answer)
            stats["correct"] += good
            for k, v in extra.items():
                stats["work"][k] = stats["work"].get(k, 0) + v
        stats["seconds"] = perf_counter()-start
        if stats["retried"] + result["paired"]["controller"][domain]["solved"] != len(tasks[domain]):
            raise IntegrityError("incorrect number of retries")
    dump(dest / f"{seed}.json", row)
    return {"seed": seed, "domains": row["domains"], "sha256": file_digest(dest / f"{seed}.json")}


def compare(data, out, dest, binary, workers):
    source = source_id()
    baseline = run.summarize(data, out)
    n = baseline["plan"]["seeds"]
    dest.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(workers) as pool:
        rows = list(pool.map(second_pass, [(data, out, i, binary, dest) for i in range(n)]))
    if source_id() != source:
        raise IntegrityError("changed deep solver")
    total = {}
    for d in rsi.DOMAINS:
        old = baseline["after_gate"]["controller"][d]
        extra = [r["domains"][d] for r in rows]
        total[d] = {"n": old["n"], "base": old["correct"], "base_accepted": old["solved"],
                    "accepted": old["solved"] + sum(x["accepted"] for x in extra),
                    "correct": old["correct"] + sum(x["correct"] for x in extra),
                    "extra_work": {k: sum(x["work"].get(k, 0) for x in extra)
                                   for k in sorted({k for x in extra for k in x["work"]})}}
    dump(dest / "comparison.json", {"source": source, "summary": total, "seeds": rows})
    print(json.dumps(total, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["solve", "stress", "compare"])
    for arg in ("parent", "data", "refs", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--seed", type=int, default=0, help="frozen controller seed")
    parser.add_argument("--draw", type=int, default=71931, help="stress generator seed")
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--domain", choices=rsi.DOMAINS, default="nnps")
    parser.add_argument("--extended", action="store_true")
    args = parser.parse_args()
    run.protocol(args.data, args.refs, args.out)
    if args.command != "solve" and args.output is None:
        parser.error("supply --output")
    model, budget = run.selected(args.parent, args.data, args.out, args.seed)
    with TemporaryDirectory() as work:
        binary = programs.build(Path(work) / "frontier")
        if args.command == "compare":
            return compare(args.data, args.out, args.output, binary, args.workers)
        if args.command == "stress":
            keys = checked(args.data, "reserved.json", load(args.data / "seals.json"))
            reserved = {d: set(v) for d, v in keys.items()}
            for row in load(args.out / str(args.seed) / "candidate/history.json"):
                for d in reserved:
                    reserved[d].add(row[d]["practice"])
            return shifted(binary, model, budget, reserved, args.draw, args.count, args.output)
        task = context(args.domain, json.load(sys.stdin)).task
        base, answer, work = solve(binary, model, budget, args.domain, task, args.extended)
        mod = rsi.DOMAINS[args.domain]
        print(json.dumps({"route": base.route or "second_pass", "base_cost": base.cost,
                          "extra_work": work, "answer": mod.render(mod.to_answer(answer)) if answer else None}))


if __name__ == "__main__":
    main()
