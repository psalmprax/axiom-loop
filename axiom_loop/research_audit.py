"""Read-only replay of a research campaign, including rejected seeds and ablations."""
import argparse
import json
from pathlib import Path

from . import memory, rsi
from .core import IntegrityError, digest
from .research import cohort, evaluate, run, train, verify
from .research.controller import ABLATIONS


def verify_rows(tasks, rows, budget):
    for d, mod in rsi.DOMAINS.items():
        for task, row in zip(tasks[d], rows[d], strict=True):
            cost, answer = row[:2]
            if answer is None:
                if cost != budget[d] + 1:
                    raise IntegrityError("inconsistent failure cost")
            elif not (0 <= cost <= budget[d] and verify.checker(d, task)(answer)
                      and verify.replay(d, task, answer)):
                raise IntegrityError("invalid accepted proposal")
            if len(row) == 5:
                _, _, _, spent, checks = row
                if not 0 <= checks * mod.VERIFY_TICKS <= spent <= budget[d]:
                    raise IntegrityError("invalid recorded work")
                if answer is not None and spent != cost:
                    raise IntegrityError("unaccounted work")


def audit(parent, data, refs, out):
    settings = run.protocol(data, refs, out)
    system, folder, used, card, records = cohort.baseline(parent)
    summary = run.summarize(data, out)
    plan = summary["plan"]
    if (system != plan["parent"] or records[-1]["hash"] != plan["ledger"]
            or card["budget"] != plan["budget"] or card["alpha"] != plan["alpha"]):
        raise IntegrityError("different source")
    seals = cohort.load(data / "seals.json")
    reserved = {d: set(keys) for d, keys in cohort.checked(data, "reserved.json", seals).items()}
    reference_seals = cohort.load(refs / "seals.json")
    budget = plan["budget"]
    for i, result in enumerate(summary["seeds"]):
        dest = out / str(i)
        _, manifest = run.verify_result(data, out, i)
        train.restore(cohort.load(folder / memory.FILE), dest / "candidate", manifest)
        history = cohort.load(dest / "candidate/history.json")
        if len(history) != plan["generations"]:
            raise IntegrityError("training length changed")
        for entry in history:
            for d in rsi.DOMAINS:
                if entry[d]["practice"] in reserved[d]:
                    raise IntegrityError("practice collided with reserved task")
        ref = cohort.checked(refs, f"reference-{i}.json", reference_seals)
        if ref["cohort"] != digest(seals):
            raise IntegrityError("reference belongs to another campaign")
        evidence = cohort.load(dest / "evidence.json")
        raw = cohort.load(dest / "raw.json")
        if ref["test"] != raw["reference"] or ref["gate"] != evidence["reference"]:
            raise IntegrityError("reference rows changed")
        for part, count in (("train", 2*plan["generations"]), ("dev", 40),
                            ("gate", plan["gate"]), ("test", plan["tests"])):
            tasks = cohort.checked(data, f"{part}-{i}.json", seals)
            for d, mod in rsi.DOMAINS.items():
                if len(tasks[d]) != count:
                    raise IntegrityError("wrong shard size")
                for t in tasks[d]:
                    key = mod.novel_key(t)
                    if key in used[d] or key not in reserved[d]:
                        raise IntegrityError("duplicate or unreserved task")
                    if part in ("train", "dev") and "hidden" in t:
                        raise IntegrityError("training label leak")
                    used[d].add(key)
            if part == "gate":
                for arm in ("current", "reference"):
                    verify_rows(tasks, evidence[arm], budget)
            if part != "test":
                continue
            for arm in ("candidate", "reference"):
                verify_rows(tasks, raw[arm], budget)
            if evaluate.compare(tasks, raw["candidate"], raw["reference"], budget) != result["paired"]:
                raise IntegrityError("hidden score mismatch")
            n = settings["ablate"]
            if n:
                sample = {d: rows[:n] for d, rows in tasks.items()}
                control = {d: rows[:n] for d, rows in raw["candidate"].items()}
                for name in ABLATIONS:
                    verify_rows(sample, raw[name], budget)
                    if evaluate.compare(sample, raw[name], control, budget) != result["ablations"][name]:
                        raise IntegrityError("ablation mismatch")
    saved = out / "summary.json"
    if saved.exists() and summary != cohort.load(saved):
        raise IntegrityError("aggregate report changed")
    return summary["after_gate"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("parent", "data", "refs", "out"):
        parser.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2))
