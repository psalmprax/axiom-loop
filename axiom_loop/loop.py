"""propose -> verify -> retrain -> gate, over all three projects with one shared model.

Each iteration: the incumbent searches fresh training tasks in every project;
only solutions the project's own (pinned) verifier accepts become training
data; a candidate model is trained on everything verified so far; candidate
and incumbent are run on the frozen holdouts; the candidate replaces the
incumbent only if the paired sign test says it is better and no project got
significantly worse. The first incumbent is the projects' own non-neural
search (uniform proposals), so the first gate asks whether the model beats it.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from . import model as M
from . import vocab
from .core import FrozenHoldout, Ledger, PairedResult, VerifierPin, digest, file_digest, gate
from .domains import Domain, default

HOLDOUT_SEED = 10_000_000
TRAIN_SEED = 1_000


def _domains(scale: str) -> dict[str, Domain]:
    return {d.name: d for d in default(scale)}


def _solve_batch(args) -> list[dict]:
    model_dir, scale, name, tasks, collecting, seed = args
    dom = _domains(scale)[name]
    scorer = M.UniformScorer() if model_dir is None else M.Scorer(M.load(model_dir))
    try:
        return [dom.solve(scorer, t, collecting=collecting, seed=seed + i) for i, t in enumerate(tasks)]
    finally:
        scorer.close()


def solve_all(pool, model_dir, scale, name, tasks, *, collecting=False, seed=0, workers=2) -> list[dict]:
    chunks = [tasks[i::workers] for i in range(workers)]
    futures = [pool.submit(_solve_batch, (model_dir, scale, name, c, collecting, seed + 100_000 * i))
               for i, c in enumerate(chunks) if c]
    parts = [f.result() for f in futures]
    out: list[dict | None] = [None] * len(tasks)
    for i, part in enumerate(parts):
        for j, r in enumerate(part):
            out[i + j * workers] = r
    return out  # type: ignore[return-value]


def summarize(results: list[dict]) -> dict[str, Any]:
    errors = sum(str(r.get("action", "")).startswith("judge_error") for r in results)
    return {"n": len(results), "verified": sum(r["verified"] for r in results), "judge_errors": errors,
            "correct": sum(r["correct"] for r in results),
            "mean_cost": float(np.mean([r["cost"] for r in results])) if results else None}


class Run:
    def __init__(self, workdir: str | Path, scale: str = "small", seed: int = 0, workers: int = 2,
                 steps: int = 400):
        self.dir = Path(workdir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.scale, self.seed, self.workers, self.steps = scale, seed, workers, steps
        self.domains = _domains(scale)
        self.ledger = Ledger(self.dir / "ledger.jsonl")
        self.pins = {n: VerifierPin.create(n, d.module.ROOT, d.module.PIN_FILES) for n, d in self.domains.items()}
        self.ledger.append("pins", {n: p.record() for n, p in self.pins.items()})
        self.holdouts = {}
        for i, (n, d) in enumerate(self.domains.items()):
            tasks = d.module.make_tasks(HOLDOUT_SEED + 7919 * i + seed, d.n_holdout)
            self.holdouts[n] = FrozenHoldout.freeze(n, tasks, d.module.key)
        self.ledger.append("holdouts", {n: {"seal": h.seal, "n": len(h.tasks)} for n, h in self.holdouts.items()})
        self.data: dict[str, dict[str, dict]] = {n: {} for n in self.domains}
        self.history: list[dict] = []

    def check(self) -> None:
        for p in self.pins.values():
            p.check()
        for h in self.holdouts.values():
            h.check()
        self.ledger.verify()

    def evaluate(self, pool, model_dir) -> dict[str, list[dict]]:
        self.check()
        return {n: solve_all(pool, model_dir, self.scale, n, list(self.holdouts[n].tasks), workers=self.workers)
                for n in self.domains}

    def collect(self, pool, model_dir, it: int) -> dict[str, Any]:
        self.check()
        report, batches = {}, {}
        for i, (n, d) in enumerate(self.domains.items()):   # settle the task sets before spending compute
            fresh = d.module.make_tasks(TRAIN_SEED * it + 7919 * i + self.seed, d.n_train)
            kept = [(t, d.module.key(t)) for t in fresh]
            kept = [(t, k) for t, k in kept if k not in self.holdouts[n].keys]   # a holdout task never trains
            keys = [k for _, k in kept]
            self.holdouts[n].assert_disjoint(keys)
            batches[n] = ([t for t, _ in kept], keys, len(fresh) - len(kept))
        for n, d in self.domains.items():
            tasks, keys, dropped = batches[n]
            results = solve_all(pool, model_dir, self.scale, n, tasks, collecting=True, seed=it, workers=self.workers)
            new = 0
            for t, k, r in zip(tasks, keys, results):
                if r["verified"] and k not in self.data[n] and d.module.recheck(t, r["answer"]):
                    self.data[n][k] = {"prompt": d.module.prompt_text(t), "answer": r["answer"]}
                    new += 1
            report[n] = {**summarize(results), "dropped_holdout_overlaps": dropped, "new_examples": new, "total_examples": len(self.data[n]),
                         "data_digest": digest(sorted(self.data[n].items()))}
        self.ledger.append("collect", {"iteration": it, "model": model_dir, **report})
        return report

    def sequences(self) -> list[list[int]]:
        per = {n: [vocab.sequence(n, e["prompt"], e["answer"]) for e in rows.values()] for n, rows in self.data.items()}
        biggest = max((len(v) for v in per.values()), default=0)
        out = []
        for rows in per.values():
            if rows:
                out += rows * min(5, max(1, biggest // len(rows)))
        return out

    def save(self, mdl, tag: str) -> str:
        path = self.dir / "models" / tag
        M.save(mdl, path)
        self.ledger.append("model", {"tag": tag, "sha256": file_digest(path / "model.safetensors")})
        return str(path)

    def step(self, pool, it: int, incumbent: str | None, inc_eval: dict[str, list[dict]]):
        collected = self.collect(pool, incumbent, it)
        base = M.build(self.seed) if incumbent is None else M.load(incumbent)
        t0 = time.time()
        cand, loss = M.train(base, self.sequences(), steps=self.steps, seed=self.seed + it)
        cand_dir = self.save(cand, f"cand-{it}")
        self.ledger.append("train", {"iteration": it, "loss": loss, "seconds": time.time() - t0,
                                     "examples": {n: len(v) for n, v in self.data.items()}})
        cand_eval = self.evaluate(pool, cand_dir)
        paired = [PairedResult.from_costs(n, [r["cost"] for r in inc_eval[n]], [r["cost"] for r in cand_eval[n]])
                  for n in self.domains]
        promote, why = gate(paired)
        record = {"iteration": it, "promote": promote, "reason": why,
                  "paired": [p.__dict__ for p in paired],
                  "incumbent": {n: summarize(v) for n, v in inc_eval.items()},
                  "candidate": {n: summarize(v) for n, v in cand_eval.items()},
                  "collected": collected, "train_loss": loss}
        self.ledger.append("gate", record)
        self.history.append(record)
        return (cand_dir, cand_eval) if promote else (incumbent, inc_eval)

    def run(self, iterations: int) -> list[dict]:
        with ProcessPoolExecutor(self.workers) as pool:
            incumbent: str | None = None
            inc_eval = self.evaluate(pool, None)
            self.ledger.append("baseline", {n: summarize(v) for n, v in inc_eval.items()})
            for it in range(1, iterations + 1):
                incumbent, inc_eval = self.step(pool, it, incumbent, inc_eval)
                (self.dir / "history.json").write_text(json.dumps(self.history, indent=1, default=str))
        self.ledger.append("done", {"incumbent": incumbent})
        return self.history


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--iterations", type=int, default=3)
    ap.add_argument("--scale", default="small", choices=["tiny", "small"])
    ap.add_argument("--steps", type=int, default=400)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    random.seed(a.seed)
    hist = Run(a.workdir, a.scale, a.seed, a.workers, a.steps).run(a.iterations)
    for h in hist:
        print(json.dumps({k: h[k] for k in ("iteration", "promote", "reason", "incumbent", "candidate")}, default=str))


if __name__ == "__main__":
    main()
