"""Generate disjoint cohorts before training. Only the evaluator reads final tasks."""
import argparse
import json
import random
from pathlib import Path

from .. import approval, experiment, memory, rsi
from ..core import FilePin, IntegrityError, Ledger, VerifierPin, digest, file_digest


def dump(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, separators=(",", ":"), allow_nan=False))
    tmp.replace(path)


def load(path):
    return json.loads(path.read_text())


def baseline(run):
    records = Ledger(run / "ledger.jsonl").records()
    _, _, used = rsi.checkpoint(run, records)
    pins, card = records[0]["payload"], records[1]["payload"]
    if card["backend"] != "memory" or records[-1]["kind"] != "done":
        raise IntegrityError("need a completed memory run")
    if FilePin.create("loop", rsi.ROOT, rsi.HARNESS_FILES).record()["files"] != pins["harness"]["files"]:
        raise IntegrityError("source harness changed")
    for d, mod in rsi.DOMAINS.items():
        pin = VerifierPin.create(d, mod.ROOT, mod.PIN_FILES)
        if pin.commit != pins[d]["commit"] or pin.record()["files"] != pins[d]["files"]:
            raise IntegrityError("judge mismatch")
    system = approval.system(records)
    tag = system["weights"]
    if not tag:
        raise ValueError("the baseline must have a promoted snapshot")
    folder = run / "models" / tag
    approval.check_model(folder, rsi.model_record(records, tag), "memory")
    return system, folder, used, card, records


def prepare(run, out, seeds, generations, tests, gate, extra=(), spent=0):
    if min(seeds, generations, tests, gate) < 1 or spent < 0:
        raise ValueError("counts must be positive")
    system, folder, used, card, records = baseline(run)
    out.mkdir(parents=True, exist_ok=False)
    for path in extra:
        for d, keys in load(path).items():
            used[d].update(keys)
    plan = dict(seeds=seeds, generations=generations, tests=tests, gate=gate,
                budget=card["budget"], alpha=card["alpha"],
                prior_attempts=spent+sum(r["kind"] == "certificate" for r in records),
                parent=system, snapshot=file_digest(folder / memory.FILE),
                ledger=records[-1]["hash"], excluded={d: digest(sorted(v)) for d, v in used.items()},
                primary="paired judge cost, hidden correctness reported separately")
    dump(out / "plan.json", plan)
    rng = random.Random(digest(plan))
    for part, n in (("test", tests), ("gate", gate), ("dev", 40), ("train", generations * 2)):
        for seed in range(seeds):
            shard = {}
            for d, mod in rsi.DOMAINS.items():
                tasks = shard[d] = []
                for _ in range(100 + n):
                    for t in mod.make_tasks(rng.getrandbits(31), min(64, max(8, n - len(tasks)))):
                        key = mod.novel_key(t)
                        if key in used[d]:
                            continue
                        used[d].add(key)
                        if part in ("train", "dev"):
                            del t["hidden"]
                        tasks.append(t)
                        if len(tasks) == n:
                            break
                    if len(tasks) == n:
                        break
                if len(tasks) != n:
                    raise RuntimeError("exhausted unique draws")
            dump(out / f"{part}-{seed}.json", shard)
            print(part, seed, flush=True)
    # A generated practice task may never collide with any reserved task.
    dump(out / "reserved.json", {d: sorted(v) for d, v in used.items()})
    dump(out / "seals.json", {p.name: file_digest(p) for p in sorted(out.glob("*.json"))})


def checked(out, name, seals):
    path = out / name
    if file_digest(path) != seals[name]:
        raise IntegrityError(f"modified cohort: {name}")
    return load(path)


def reference(system, sc, tasks, budget):
    return {d: [experiment.solve(system, sc, d, mod.context(t), budget[d])
                for t in tasks[d]] for d, mod in rsi.DOMAINS.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--exclude", type=Path, action="append", default=[])
    for key, default in dict(seeds=10, generations=100, tests=500, gate=240).items():
        parser.add_argument("--" + key, type=int, default=default, help="count per domain per seed")
    parser.add_argument("--spent", type=int, default=0, help="additional attempts already spent on this parent")
    args = parser.parse_args()
    prepare(args.run, args.out, args.seeds, args.generations, args.tests, args.gate, args.exclude, args.spent)
