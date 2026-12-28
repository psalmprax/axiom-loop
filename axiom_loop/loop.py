"""propose -> verify -> retrain -> gate, over all three projects with one shared model.

Each iteration: pick a parent model, let it search fresh training tasks in
every project; only solutions the project's own (pinned) verifier accepts
become training data; a child model is trained from the parent on everything
verified so far; the child is run on the frozen holdouts and compared with the
incumbent by a paired sign test (better pooled, no project significantly
worse). The first incumbent is the projects' own non-neural search.

Two options from current self-improvement practice:

``--archive`` (Darwin Goedel Machine style): every child is kept as a possible
parent, and parents are drawn with probability rising with holdout score and
falling with how many children they already have, so a weaker model that
opened a new direction can still be built on. Without it the parent is always
the incumbent (hill climbing).

``--approval human``: a child that passes the gate is only marked pending, with
a review packet; a person promotes it with ``python -m axiom_loop.approve``.
Promotions are read back from the ledger every iteration.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing
import random
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from . import approval as A
from . import model as M
from . import vocab
from .core import FilePin, FrozenHoldout, Ledger, PairedResult, VerifierPin, digest, file_digest, gate
from .domains import Domain, default

HOLDOUT_SEED = 10_000_000
TRAIN_SEED = 1_000
HARNESS_FILES = ["axiom_loop/core.py", "axiom_loop/loop.py", "axiom_loop/approval.py", "axiom_loop/treesearch.py",
                 "axiom_loop/engine.py", "axiom_loop/vocab.py", "axiom_loop/model.py",
                 "axiom_loop/checkpoint_io.py", "axiom_loop/training_checkpoint.py",
                 "axiom_loop/domains/__init__.py", "axiom_loop/domains/nnps.py", "axiom_loop/domains/maggrav.py",
                 "axiom_loop/domains/apedp.py"]
OPERATOR_CARD = {
    "may_change": ["model weights", "the loop's own training set (judge-verified solutions only)"],
    "may_not_change": ["project verifiers (commit + file hashes)", "frozen holdouts (sealed)",
                       "gate, ledger, task generators and adapters (hash-pinned for the run)"],
    "promotion": "paired sign test on frozen holdouts: pooled p <= 0.05 and no project significantly worse",
}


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


def score(evals: dict[str, list[dict]]) -> float:
    """Mean solved fraction across projects: what parent selection ranks by."""
    return float(np.mean([sum(r["verified"] for r in v) / max(1, len(v)) for v in evals.values()]))


def parent_weights(entries: list[dict[str, Any]], sharpness: float = 10.0) -> list[float]:
    """DGM-style: sigmoid of score above the archive median, divided by (1 + children)."""
    s = np.array([e["score"] for e in entries])
    mid = float(np.median(s))
    return [1 / (1 + math.exp(-sharpness * (e["score"] - mid))) / (1 + e["children"]) for e in entries]


class Run:
    def __init__(self, workdir: str | Path, scale: str = "small", seed: int = 0, workers: int = 2,
                 steps: int = 400, archive: bool = False, approval: str = "auto"):
        if approval not in ("auto", "human"):
            raise ValueError("approval is auto or human")
        self.dir = Path(workdir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.scale, self.seed, self.workers, self.steps = scale, seed, workers, steps
        self.use_archive, self.approval = archive, approval
        self.domains = _domains(scale)
        self.ledger = Ledger(self.dir / "ledger.jsonl")
        self.pins = {n: VerifierPin.create(n, d.module.ROOT, d.module.PIN_FILES) for n, d in self.domains.items()}
        self.harness = FilePin.create("axiom-loop", Path(__file__).resolve().parents[1], HARNESS_FILES)
        self.ledger.append("pins", {**{n: p.record() for n, p in self.pins.items()}, "harness": self.harness.record()})
        self.ledger.append("operator_card", {**OPERATOR_CARD, "archive": archive, "approval": approval,
                                             "scale": scale, "seed": seed, "steps": steps})
        self.holdouts = {}
        for i, (n, d) in enumerate(self.domains.items()):
            tasks = d.module.make_tasks(HOLDOUT_SEED + 7919 * i + seed, d.n_holdout)
            self.holdouts[n] = FrozenHoldout.freeze(n, tasks, d.module.key)
        self.ledger.append("holdouts", {n: {"seal": h.seal, "n": len(h.tasks)} for n, h in self.holdouts.items()})
        self.data: dict[str, dict[str, dict]] = {n: {} for n in self.domains}
        self.archive: dict[str, dict[str, Any]] = {}
        self.history: list[dict] = []

    # -- integrity -------------------------------------------------------
    def check(self) -> None:
        for p in self.pins.values():
            p.check()
        self.harness.check()
        for h in self.holdouts.values():
            h.check()
        self.ledger.verify()

    @property
    def incumbent(self) -> str:
        return A.incumbent(self.ledger.records())

    def model_dir(self, tag: str) -> str | None:
        return None if tag == A.BASELINE else self.archive[tag]["dir"]

    # -- work ------------------------------------------------------------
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
            report[n] = {**summarize(results), "dropped_holdout_overlaps": dropped, "new_examples": new,
                         "total_examples": len(self.data[n]), "data_digest": digest(sorted(self.data[n].items()))}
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

    def add(self, tag: str, model_dir: str | None, evals: dict[str, list[dict]], parent: str | None) -> None:
        self.archive[tag] = {"tag": tag, "dir": model_dir, "evals": evals, "score": score(evals),
                             "children": 0, "parent": parent}

    def select_parent(self, it: int) -> tuple[str, dict[str, float]]:
        inc = self.incumbent
        if not self.use_archive:
            return inc, {inc: 1.0}
        entries = list(self.archive.values())
        w = parent_weights(entries)
        rng = random.Random(self.seed * 1_000_003 + it)
        pick = rng.choices(entries, weights=w)[0]["tag"]
        return pick, {e["tag"]: round(x / sum(w), 4) for e, x in zip(entries, w)}

    def review_packet(self, tag: str, paired: list[PairedResult], inc: str) -> str:
        """Short, checkable evidence for the person deciding: totals, and the tasks won and lost."""
        lines = [f"# Review: {tag} vs incumbent {inc}", "",
                 "| project | incumbent solved | candidate solved | wins | losses | p (better) | p (worse) |",
                 "|---|---|---|---|---|---|---|"]
        cand, base = self.archive[tag]["evals"], self.archive[inc]["evals"]
        for p in paired:
            lines.append(f"| {p.domain} | {sum(r['verified'] for r in base[p.domain])} | "
                         f"{sum(r['verified'] for r in cand[p.domain])} | {p.wins} | {p.losses} | "
                         f"{p.p_better:.3g} | {p.p_worse:.3g} |")
        for n, d in self.domains.items():
            mod = d.module
            lost = [i for i, (a, b) in enumerate(zip(base[n], cand[n])) if b["cost"] > a["cost"]]
            won = [i for i, (a, b) in enumerate(zip(base[n], cand[n])) if b["cost"] < a["cost"]]
            lines += ["", f"## {n}: {len(won)} won, {len(lost)} lost"]
            for label, idx in (("lost", lost[:5]), ("won", won[:5])):
                for i in idx:
                    t = self.holdouts[n].tasks[i]
                    ans = cand[n][i]["answer"] or base[n][i]["answer"]
                    shown = mod.render(ans[:-1] if mod.NAME == "nnps" and ans and ans[-1] == vocab.EOS else ans) \
                        if ans else "-"
                    lines.append(f"- {label} task {i}: cost {base[n][i]['cost']} -> {cand[n][i]['cost']}; "
                                 f"prompt `{mod.prompt_text(t)}`; answer `{shown}`; "
                                 f"wrong per hidden truth: {cand[n][i]['verified'] and not cand[n][i]['correct']}")
        path = self.dir / "review" / f"{tag}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text("\n".join(lines) + "\n")
        return str(path)

    def step(self, pool, it: int) -> dict[str, Any]:
        inc = self.incumbent                         # promotions made by a person are picked up here
        parent, weights = self.select_parent(it)
        self.ledger.append("select", {"iteration": it, "parent": parent, "incumbent": inc, "weights": weights})
        collected = self.collect(pool, self.model_dir(parent), it)
        base = M.build(self.seed) if parent == A.BASELINE else M.load(self.model_dir(parent))
        t0 = time.time()
        tag = f"cand-{it}"
        checkpoint = self.dir / "training" / (tag + ".ckpt")
        child, loss = M.train(base, self.sequences(), steps=self.steps, seed=self.seed + it,
                              checkpoint=checkpoint, resume=checkpoint.exists())
        child_dir = self.save(child, tag)
        self.ledger.append("train", {"iteration": it, "tag": tag, "parent": parent, "loss": loss,
                                     "seconds": time.time() - t0,
                                     "examples": {n: len(v) for n, v in self.data.items()},
                                     "training_checkpoint_sha256": file_digest(checkpoint) if checkpoint.is_file() else None})
        evals = self.evaluate(pool, child_dir)
        self.add(tag, child_dir, evals, parent)
        self.archive[parent]["children"] += 1
        inc_evals = self.archive[inc]["evals"]
        paired = [PairedResult.from_costs(n, [r["cost"] for r in inc_evals[n]], [r["cost"] for r in evals[n]])
                  for n in self.domains]
        passed, why = gate(paired)
        status = "rejected" if not passed else ("promoted" if self.approval == "auto" else "pending")
        record = {"iteration": it, "tag": tag, "parent": parent, "gated_against": inc, "status": status,
                  "promote": status == "promoted", "reason": why, "paired": [p.__dict__ for p in paired],
                  "incumbent": {n: summarize(v) for n, v in inc_evals.items()},
                  "candidate": {n: summarize(v) for n, v in evals.items()},
                  "collected": collected, "train_loss": loss}
        if passed:
            record["review"] = self.review_packet(tag, paired, inc)
        self.ledger.append("gate", record)
        if status == "promoted":
            self.ledger.append("promote", {"tag": tag, "by": "gate", "gated_against": inc, "path": child_dir,
                                           "model_sha256": A.model_sha(self.ledger.records(), tag)})
        self.history.append(record)
        return record

    def run(self, iterations: int) -> list[dict]:
        # spawn, not fork: a child forked after torch has trained in this process can deadlock in libgomp
        with ProcessPoolExecutor(self.workers, mp_context=multiprocessing.get_context("spawn")) as pool:
            base = self.evaluate(pool, None)
            self.add(A.BASELINE, None, base, None)
            self.ledger.append("baseline", {n: summarize(v) for n, v in base.items()})
            for it in range(1, iterations + 1):
                self.step(pool, it)
                (self.dir / "history.json").write_text(json.dumps(self.history, indent=1, default=str))
        records = self.ledger.records()
        self.ledger.append("done", {"incumbent": A.incumbent(records), "pending": sorted(A.pending(records))})
        return self.history


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--iterations", type=int, default=3)
    ap.add_argument("--scale", default="small", choices=["tiny", "small"])
    ap.add_argument("--steps", type=int, default=400)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--archive", action="store_true", help="keep every child as a possible parent (DGM style)")
    ap.add_argument("--approval", default="auto", choices=["auto", "human"])
    a = ap.parse_args()
    hist = Run(a.workdir, a.scale, a.seed, a.workers, a.steps, a.archive, a.approval).run(a.iterations)
    for h in hist:
        print(json.dumps({k: h[k] for k in ("iteration", "tag", "parent", "status", "reason")}, default=str))


if __name__ == "__main__":
    main()
