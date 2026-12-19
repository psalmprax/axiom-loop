"""Judges are instruments, so they get measured.

A judge's wrong-accept rate is estimated on canary tasks whose answer is known
to the harness (never to the model). ``quarantined`` says when the loop may no
longer learn from a judge on its word alone.

``python -m axiom_loop.audit apedp --tasks 24`` runs the APEDP-X canary audit:
each task is judged twice, once with the true formula structure among the
proposals and once without it, and every confirmed law is compared with the
truth and put through the truth-free replication key.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import Any


def clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Exact two-sided confidence interval for a binomial proportion."""
    from scipy.stats import beta
    if n == 0:
        return 0.0, 1.0
    a = (1 - conf) / 2
    lo = 0.0 if k == 0 else float(beta.ppf(a, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a, k + 1, n - k))
    return lo, hi


def quarantined(wrong: int, accepted: int, limit: float = 0.10, conf: float = 0.95) -> bool:
    """True once we are confident the wrong-accept rate is above the limit."""
    return clopper_pearson(wrong, accepted, conf)[0] > limit


def apedp_canaries(n_tasks: int, seed: int, extra: int = 5) -> dict[str, Any]:
    from .domains import apedp
    tasks = apedp.make_tasks(seed, n_tasks)
    rng = random.Random(seed)
    rows = []
    for i, task in enumerate(tasks):
        truth = apedp.usable(task["hidden"]["tokens"])
        distractors: list[str] = []
        while len(distractors) < extra + 1:
            f = apedp.usable(apedp._random_tree(rng, rng.randint(3, apedp.MAX_NODES)))
            if f is not None and f != truth and f not in distractors:
                distractors.append(f)
        for condition, formulas in (("truth offered", [truth, *distractors[:extra]]),
                                    ("truth withheld", distractors)):
            t0 = time.time()
            c = apedp.confirm(task, formulas)
            row = {"task": i, "condition": condition, "hidden": task["hidden"]["law"], **c,
                   "seconds": round(time.time() - t0, 2)}
            if c["confirmed"]:
                row["agreement"] = apedp.agreement(task, c["law"])
                row["replication"] = apedp.replicate(task, c["law"])
            rows.append(row)
            print(json.dumps(row, default=str), flush=True)
    summary = {}
    for condition in ("truth offered", "truth withheld"):
        sub = [r for r in rows if r["condition"] == condition]
        conf = [r for r in sub if r["confirmed"]]
        wrong = [r for r in conf if not r["agreement"]["right"]]
        both = [r for r in conf if r["replication"]["passed"]]
        wrong_both = [r for r in both if not r["agreement"]["right"]]
        summary[condition] = {
            "tasks": len(sub), "confirmed": len(conf), "judge_errors": sum(r["action"].startswith("judge_error") for r in sub),
            "wrong_among_confirmed": len(wrong), "wrong_rate_ci95": clopper_pearson(len(wrong), len(conf)),
            "pass_replication": len(both), "wrong_after_both_keys": len(wrong_both),
            "wrong_rate_after_both_ci95": clopper_pearson(len(wrong_both), len(both)),
            "right_rejected_by_replication": sum(r["agreement"]["right"] and not r["replication"]["passed"] for r in conf),
            "quarantine_judge_alone": quarantined(len(wrong), len(conf)),
        }
    return {"seed": seed, "rows": rows, "summary": summary}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("judge", choices=["apedp"])
    ap.add_argument("--tasks", type=int, default=24)
    ap.add_argument("--seed", type=int, default=77)
    ap.add_argument("--out", default="runs/audit/apedp_canaries.json")
    a = ap.parse_args()
    report = apedp_canaries(a.tasks, a.seed)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(report, indent=1, default=str))
    print(json.dumps(report["summary"], indent=1, default=str))


if __name__ == "__main__":
    main()
