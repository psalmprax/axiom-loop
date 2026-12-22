"""Rescore frozen memory and NeoX systems on more generator seeds.

Run with python -m scripts.validate_transfer OUT TRAIN_SEED. Collect paired
results for the same examples, separating prompts new to the memory snapshot.
"""
import argparse
import json
from pathlib import Path

from axiom_loop import experiment, memory, rsi
from axiom_loop.core import Ledger, digest


def draw(mod, used, seed, n):
    tasks = []
    for i in range(100):
        batch_seed = int(digest(["final", seed, mod.NAME, i])[:8], 16) % (2**31 - 1)
        for t in mod.make_tasks(batch_seed, n):
            key = mod.novel_key(t)
            if key not in used:
                used.add(key)
                tasks.append(t)
                if len(tasks) == n:
                    return tasks
    raise RuntimeError("exhausted test draws")


def validate(out, seed, seeds):
    plan = json.loads((out / "preregistration.json").read_text())
    original = json.loads((out / "results.json").read_text())
    if original["plan_sha256"] != digest(plan) or plan["backends"] != {"self": "memory", "neox": "neox"}:
        raise ValueError("need a matching memory vs NeoX experiment")
    result = original["seeds"][str(seed)]
    n = result["n_test"]
    used = {d: set() for d in rsi.DOMAINS}
    systems = {}
    report = {"training_seed": seed, "snapshots": {}, "tests": {}}
    for arm in plan["arms"]:
        directory = out / f"{arm}-s{seed}"
        records = Ledger(directory / "ledger.jsonl").records()
        _, _, draws = rsi.checkpoint(directory, records)
        for d in used:
            used[d].update(draws[d])
        system = experiment.system_at(records, plan["minutes"] * 60)
        tag = system["weights"]
        if not tag or tag != result["systems"][arm]["weights"]:
            raise ValueError("expected the original promoted systems")
        systems[arm] = system, rsi.load_scorer(directory, records, tag, arm)
        report["snapshots"][arm] = rsi.model_record(records, tag)
        if arm == "self":
            rows = json.loads((directory / "models" / tag / memory.FILE).read_text())["rows"]
            trained = {d: {text for text, _ in rows[d]} for d in used}
    # Exclude the primary evaluation tasks and every prior follow-up task.
    first = {d: draw(m, used[d], seed, n) for d, m in rsi.DOMAINS.items()}
    if digest(first) != result["tasks_sha256"]:
        raise ValueError("original test draw differs")
    for test_seed in seeds:
        tasks = {d: draw(m, used[d], test_seed, n) for d, m in rsi.DOMAINS.items()}
        entry = {"tasks_sha256": digest(tasks)}
        for d, mod in rsi.DOMAINS.items():
            novel = [mod.prompt_text(t) not in trained[d] for t in tasks[d]]
            entry[d] = {"tasks": n, "new_prompts": sum(novel)}
            for arm, (system, sc) in systems.items():
                results = [experiment.solve(system, sc, d, mod.context(t), plan["budget"][d]) for t in tasks[d]]
                correct = [r.solved and mod.truth(t, r.answer) for t, r in zip(tasks[d], results)]
                entry[d][arm] = {"solved": sum(r.solved for r in results), "correct": sum(correct),
                                 "correct_on_new": sum(a and b for a, b in zip(correct, novel))}
        report["tests"][str(test_seed)] = entry
    for _, sc in systems.values():
        sc.close()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("seed", type=int)
    parser.add_argument("--tests", type=int, nargs="+", default=[18, 19, 20])
    args = parser.parse_args()
    if args.seed in args.tests or len(set(args.tests)) != len(args.tests):
        parser.error("supply distinct new test seeds")
    print(json.dumps(validate(args.out, args.seed, args.tests), indent=2))
