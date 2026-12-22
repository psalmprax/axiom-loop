"""Apply the promoted system to a JSON task without opening a new generation.

The ledger, model and training state are never modified. The result means
the proposal passed the supplied observations, not that it is uniquely true.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path

from . import approval, engine, rsi
from .core import FilePin, IntegrityError, Ledger, VerifierPin
from .domains import maggrav, nnps


def context(domain, task):
    if domain == "nnps":
        ins, outs = task["ins"], task["outs"]
        if not (isinstance(ins, list) and isinstance(outs, list) and 1 <= len(ins) == len(outs) <= 128):
            raise ValueError("supply 1 to 128 paired examples")
        for a in ins + outs:
            if not isinstance(a, list) or len(a) > 1024 or any(type(v) is not int or abs(v) > 10**9 for v in a):
                raise ValueError("expected bounded integer lists")
        if not all(ins) or not any(outs):
            raise ValueError("each input and at least one output must be nonempty")
        dsl, _ = nnps._import()
        return nnps.context({"ins": ins, "outs": outs, "feat": dsl.features(ins, outs)})
    if domain != "mag":
        raise ValueError("unknown domain")
    # Keep the fingerprint in the exact coordinate system used at training.
    rows = {}
    for key, grid in (("train", maggrav.TRAIN_RS), ("holdout", maggrav.HOLD_RS)):
        if len(task[key]) != len(grid):
            raise ValueError(f"{key} must cover its measurement grid")
        rows[key] = []
        for i, (bounds, (r, s)) in enumerate(zip(task[key], grid)):
            if not isinstance(bounds, list) or len(bounds) != 2 or not all(isinstance(v, str) for v in bounds):
                raise ValueError("supply [low, high] as rational strings")
            lo, hi = map(Fraction, bounds)
            if not 0 < lo <= hi:
                raise ValueError("expected a positive interval")
            rows[key].append([f"{key}-{i}", "run", str(r), str(s), str(lo), str(hi)])
    return maggrav.context(rows)


def solve(directory: Path, domain: str, task: dict):
    log = directory / "ledger.jsonl"
    if not log.is_file():
        raise ValueError("missing run ledger")
    records = Ledger(log).records()
    system = approval.system(records)
    card = next(r["payload"] for r in records if r["kind"] == "operator_card")
    pins = next(r["payload"] for r in records if r["kind"] == "pins")
    mod = rsi.DOMAINS[domain]
    harness = FilePin.create("axiom-loop", rsi.ROOT, rsi.HARNESS_FILES)
    judge = VerifierPin.create(domain, mod.ROOT, mod.PIN_FILES)
    if (harness.record()["files"] != pins["harness"]["files"]
            or judge.commit != pins[domain]["commit"] or judge.record()["files"] != pins[domain]["files"]):
        raise IntegrityError("run and local search or judge code differ")
    ctx = context(domain, task)
    budget = card["budget"][domain]
    rule = system["rules"][domain]
    tag = system["weights"]
    scorer = rsi.load_scorer(directory, records, tag, tag) if tag and rule["use"] else rsi.UNIFORM
    try:
        result = engine.search(ctx, scorer, rule["priority"], rule["consult"], budget)
        answer = mod.render(mod.to_answer(result.answer)) if result.solved else None
        return {**asdict(result), "answer": answer, "budget": budget, "scorer": scorer.name,
                "system": approval.system_id(system), "weights": tag}
    finally:
        scorer.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("domain", choices=rsi.DOMAINS)
    args = parser.parse_args()
    try:
        print(json.dumps(solve(args.directory, args.domain, json.load(sys.stdin))))
    except (ValueError, KeyError, TypeError, ZeroDivisionError, IntegrityError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
