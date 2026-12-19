"""Measure what the engine's ticks buy in real time on this machine.

A tick is meant to be one microsecond. Run from the repository root on a quiet machine:

    python -m scripts.calibrate [--out FILE] [--memory RUN/models/TAG]

For each kind of search the report gives wall-clock time against charged ticks, and a
least-squares fit of real microseconds per operation next to the price the engine charges.

    blind    no model; repeated states reuse their expansion
    bag      a model consulted once for a bag of tokens
    root     a model consulted at the first step, by bag afterwards
    always   a model consulted at every step
    memory   a retrieval snapshot (optional)

Each pop is followed by one expansion or one judge call, so the pop price cannot be fitted
on its own: the fitted "expand" and "verify" rows include it, and so do the charged ones.
"template" is the extra time of an expansion that has to order its next tokens afresh.
"model token" counts the tokens a model call has to run, which is the part of its query
that the call before it did not already begin with; the model scorers here keep the
engine's cached prompt (axiom_loop/representation/reuse.py), and every search starts with
that cache forgotten. The fit is constrained to be nonnegative.

Kinds whose ratios differ are not comparable in ticks: a saving in ticks between them need
not be a saving in time. The prices live in axiom_loop/engine.py, axiom_loop/memory.py and
the domain modules. Every run pins those files in its ledger, so a new price starts a new
lineage and earlier runs keep working only with the code that made them.
"""
import argparse
import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np
from scipy.optimize import nnls

from axiom_loop import engine, memory, model as M, rsi
from axiom_loop.core import file_digest
from axiom_loop.domains import maggrav, nnps
from axiom_loop.representation.reuse import ReusingScorer

BUDGET = 150_000
RULES = {"always": (("1",), ("L",)),
         "root": (("-", "1", "d"), ("-", "L", "*", "2", "o")),
         "bag": (("L",), ("-", "L", "*", "2", "*", "2", "o"))}
COLUMNS = ("per search", "expand", "template", "verify nnps", "verify mag", "model call", "model token")
SPREAD = 1.5


def measure(mod, task, scorer, consult, priority, repeats):
    """Best wall-clock of a few cold searches. Counts and charges do not depend on timing."""
    best = None
    for _ in range(repeats):
        if isinstance(scorer, M.Scorer):
            scorer.cache.clear()
            scorer.forget()                              # every search pays for its own prompt
        ctx = mod.context(task)
        start = time.perf_counter()
        r = engine.search(ctx, scorer, priority, consult, BUDGET)
        wall = (time.perf_counter() - start) * 1e6
        best = wall if best is None else min(best, wall)
    factor = getattr(scorer, "factor", 1.0)              # both parts of a model call grow with the model
    return dict(domain=mod.NAME, wall=best, charged=r.spent, expands=r.expands, templates=r.templates,
                verifies=r.verifies, forwards=r.forwards * factor, tokens=r.fwd_tokens * factor)


def fit(rows):
    a = np.array([[1, r["expands"], r["templates"], r["verifies"] * (r["domain"] == "nnps"),
                   r["verifies"] * (r["domain"] == "mag"), r["forwards"], r["tokens"]] for r in rows], float)
    y = np.array([r["wall"] for r in rows])
    keep = [i for i in range(a.shape[1]) if a[:, i].any()]
    coef, _ = nnls(a[:, keep], y)          # no operation takes negative time
    left = ((y - a[:, keep] @ coef) ** 2).sum()
    return {"microseconds": {COLUMNS[i]: round(float(c), 2) for i, c in zip(keep, coef)},
            "r2": round(float(1 - left / ((y - y.mean()) ** 2).sum()), 4), "runs": len(rows)}


def charged():
    pop = engine.TICKS["pop"]
    return {"expand": engine.TICKS["expand"] + pop,
            "template": engine.TICKS["template"], "verify nnps": nnps.VERIFY_TICKS + pop,
            "verify mag": maggrav.VERIFY_TICKS + pop, "model call": engine.TICKS["fwd0"],
            "model token": engine.TICKS["fwd_tok"]}


def calibrate(tasks=12, rounds=2, repeats=3, snapshot=None):
    if min(tasks, rounds, repeats) < 1:
        raise ValueError("counts must be positive")
    models = [M.build(0), M.build(0, num_hidden_layers=6, intermediate_size=768)]
    scorers = [ReusingScorer(m, uid=f"m{i}") for i, m in enumerate(models)]
    blind = M.UniformScorer()
    recall = memory.Scorer(snapshot, rsi.DOMAINS, "calibrate") if snapshot else None
    rows = {k: [] for k in ("blind", *RULES, *(["memory"] if recall else []))}
    for rep in range(rounds):
        for mod in (nnps, maggrav):
            for task in mod.make_tasks(100 + rep, tasks):
                for kind, (consult, priority) in RULES.items():
                    rows["blind"].append(measure(mod, task, blind, consult, priority, repeats))
                    for scorer in scorers:
                        rows[kind].append(measure(mod, task, scorer, consult, priority, 1))
                if recall:
                    rule = rsi.default_rules()[mod.NAME]
                    rows["memory"].append(measure(mod, task, recall, rule["consult"], rule["priority"], repeats))
    for scorer in scorers:
        scorer.close()
    kinds = {}
    for kind, runs in rows.items():
        wall, paid = sum(r["wall"] for r in runs), sum(r["charged"] for r in runs)
        kinds[kind] = dict(runs=len(runs), wall_s=round(wall / 1e6, 3), charged_s=round(paid / 1e6, 3),
                           ticks_per_microsecond=round(paid / wall, 3))
    ratios = [k["ticks_per_microsecond"] for k in kinds.values()]
    return dict(host=dict(platform=platform.platform(), python=platform.python_version(), numpy=np.__version__,
                          cpus=os.cpu_count()),
                engine=file_digest(Path(engine.__file__)), budget=BUDGET, charged=charged(), kinds=kinds,
                reuse=dict(exact=all(s.reuse for s in scorers), rewind=all(s.rewind for s in scorers)),
                fit={"blind": fit(rows["blind"]), "model": fit([r for k in RULES for r in rows[k]]),
                     "all": fit([r for k in ("blind", *RULES) for r in rows[k]])},
                spread=round(max(ratios) / min(ratios), 2), comparable=max(ratios) / min(ratios) <= SPREAD)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, help="write the report as JSON to a new file")
    p.add_argument("--memory", type=Path, help="a memory snapshot folder to include")
    p.add_argument("--tasks", type=int, default=12)
    p.add_argument("--rounds", type=int, default=2)
    p.add_argument("--repeats", type=int, default=3, help="cold repeats of each model-free search, best kept")
    a = p.parse_args()
    if a.out and a.out.exists():
        p.error("choose a new output file")
    report = calibrate(a.tasks, a.rounds, a.repeats, a.memory)
    print(f"{'kind':8} {'runs':>5} {'wall s':>9} {'charged s':>10} {'ticks per microsecond':>22}")
    for kind, k in report["kinds"].items():
        print(f"{kind:8} {k['runs']:5} {k['wall_s']:9.2f} {k['charged_s']:10.2f} {k['ticks_per_microsecond']:22.2f}")
    print(f"\n{'operation':12} {'charged':>8} {'blind fit':>10} {'model fit':>10} {'one fit':>10}   (microseconds)")
    for name in COLUMNS:
        cells = [report["charged"].get(name),
                 *(report["fit"][k]["microseconds"].get(name) for k in ("blind", "model", "all"))]
        print(f"{name:12} " + " ".join(f"{'' if c is None else c:>{w}}" for c, w in zip(cells, (8, 10, 10, 10))))
    fits = report["fit"]
    print(f"fit quality (R2): blind {fits['blind']['r2']}, model {fits['model']['r2']}, one fit {fits['all']['r2']}")
    if not report["reuse"]["rewind"]:
        print("\nThis native engine cannot roll back, so model calls run more tokens than they are charged for.",
              file=sys.stderr)
    if not report["comparable"]:
        print(f"\nThe kinds differ by {report['spread']}x. Tick savings between them are not time savings.",
              file=sys.stderr)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
