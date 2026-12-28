"""The self-rewriting loop.

The system is (weights, rules, genes):

  weights  the shared NeoX model (or none yet: blind search)
  rules    per project, two formulas (axiom_loop.rules) and a switch: which candidate to try
           next, when to pay for a model call, and whether to use the model at all
  genes    how the next model is made: training steps and rate, how many practice tasks it
           invents for itself and how often it makes them one step harder

One generation
  1. search fresh tasks with the current system; judge-accepted answers become training data
  2. invent practice tasks from the system's own picture of what its answers look like
  3. train a child; every few generations the self arm also trains a second child under one
     edited gene (or grown by a layer / wider MLPs)
  4. self arm: the child proposes new rules for its own use (sampled from the model itself,
     next to random, mutated and systematic-step rules as controls); each is scored on fresh
     development tasks by replay
  5. screening on the development tasks: is the candidate system promising against the current
     one? Is the edited child better than the plain one? (Genes only shape future candidates,
     so they move on this evidence alone.)
  6. certificate: a promising candidate system is tested against the current system on fresh,
     never-reused tasks at equal compute, with an anytime-valid test that may keep sampling
     for as long as it stays promising; all tests of a run share one error budget (cert.py)
  7. the system (weights and rules) changes only with a certificate, or is left pending for a
     person with --approval human

The frozen arm runs the same loop with rules and genes fixed: the control.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import random
import time
from pathlib import Path
from typing import Any

import numpy as np

from . import approval as A
from . import audit, cert, dreams, engine, grow, memory, rules, vocab
from . import model as M
from .core import FilePin, IntegrityError, Ledger, VerifierPin, digest, file_digest
from .domains import maggrav, nnps
from .representation.reuse import ReusingScorer

DOMAINS = {"nnps": nnps, "mag": maggrav}
UNIFORM = M.UniformScorer()
ROOT = Path(__file__).resolve().parents[1]
HARNESS_FILES = [f"axiom_loop/{n}.py" for n in ("core", "cert", "engine", "rules", "rsi", "approval", "audit",
                                                "dreams", "grow", "vocab", "model", "memory", "checkpoint_io", "training_checkpoint")] + \
                ["axiom_loop/domains/nnps.py", "axiom_loop/domains/maggrav.py",
                 "axiom_loop/representation/reuse.py"]     # the scorer whose real cost the prices describe
SCALES = {
    "small": dict(budget={"nnps": 60_000.0, "mag": 120_000.0}, dev=12, batch=20, max_batches=12,
                  n_model=4, n_prior=3, n_mut=3, min_gain=0.5, train_batch=32, pool_cap=3000,
                  gene_every=3, gene_gain=1.5, screen=1.0),
    "tiny": dict(budget={"nnps": 5_000.0, "mag": 10_000.0}, dev=4, batch=5, max_batches=2,
                 n_model=2, n_prior=2, n_mut=1, min_gain=0.1, train_batch=16, pool_cap=300,
                 gene_every=1, gene_gain=0.05, screen=-1e9),
}
GENES = {"small": {"steps": 150, "lr": 1e-3, "tasks": 40, "dreams": 150, "stretch": 0.3},
         "tiny": {"steps": 15, "lr": 2e-3, "tasks": 5, "dreams": 8, "stretch": 0.3}}
GENE_EDITS = {
    "dreams+": ("dreams", lambda v: v * 2 if v < 600 else None),
    "dreams-": ("dreams", lambda v: v // 2 if v > 40 else None),
    "stretch+": ("stretch", lambda v: round(v + 0.3, 2) if v < 0.85 else None),
    "stretch-": ("stretch", lambda v: round(v - 0.3, 2) if v > 0.05 else None),
    "steps+": ("steps", lambda v: int(v * 1.5) if v < 400 else None),
    "steps-": ("steps", lambda v: int(v / 1.5) if v > 80 else None),
    "lr+": ("lr", lambda v: v * 2 if v < 3e-3 else None),
    "lr-": ("lr", lambda v: v / 2 if v > 3e-4 else None),
}
MEMORY_GENES = {"neighbors": 32, "shortlist": 96}
MEMORY_EDITS = {
    "neighbors+": ("neighbors", lambda v: v * 2 if v < 128 else None),
    "neighbors-": ("neighbors", lambda v: v // 2 if v > 8 else None),
    "shortlist+": ("shortlist", lambda v: v * 2 if v < 128 else None),
    "shortlist-": ("shortlist", lambda v: v // 2 if v > 12 else None),
}
STRUCTURAL = ("deepen", "widen")
CARD = {
    "may_change": ["model weights (also their depth and MLP width)", "search rules (two formulas and a switch per project)",
                   "genes: training steps, learning rate, practice-task count and stretch",
                   "its own training set (judge-verified answers only)"],
    "may_not_change": ["project verifiers (commit + file hashes)", "task generators and adapters, the search engine, "
                       "the cost model, the certificate tests and the ledger (hash-pinned for the run)",
                       "which tasks a certificate uses (fresh draws, never reused)"],
    "certificates": "anytime-valid test that mean compute cost per fresh task is lower (unsolved = whole budget); "
                    "the k-th test of a run gets level alpha/(k(k+1)), so P(any false certificate, ever) <= alpha; "
                    "a project that gets significantly worse vetoes",
}


def default_rules(overrides: dict | None = None) -> dict:
    out = {d: {"priority": list(rules.DEFAULT["priority"]), "consult": list(rules.DEFAULT["consult"]), "use": True}
           for d in DOMAINS}
    for d, r in (overrides or {}).items():
        for k, v in r.items():
            if k not in ("use", "priority", "consult") or (k == "use" and type(v) is not bool):
                raise ValueError("invalid rule setting")
            if k != "use" and not rules.valid(tuple(v)):
                raise ValueError(f"not a rule: {v}")
            out[d][k] = v
    return out


def apply_edit(genes: dict, edit: str) -> dict | None:
    if edit in STRUCTURAL:
        return dict(genes)
    gene, change = (MEMORY_EDITS if edit in MEMORY_EDITS else GENE_EDITS)[edit]
    value = change(genes[gene])
    return None if value is None else {**genes, gene: value}


def sample_rule(scorer, prompt: list[int], rng: random.Random, eps: float = 0.1) -> tuple:
    """A rule sampled token by token from the model's own distribution (grammar-masked, smoothed)."""
    out: list[str] = []
    open_ = 1
    while open_:
        slack = rules.MAX_NODES - len(out) - open_
        legal = [n for n in rules.NAMES if rules.ARITY[n] <= slack]
        p = scorer.dist(prompt + rules.to_ids(out), rules.to_ids(legal))
        p = (1 - eps) * p + eps / len(legal)
        t = rng.choices(legal, weights=p.tolist())[0]
        out.append(t)
        open_ += rules.ARITY[t] - 1
    return tuple(out)


def checkpoint(directory, records):
    """Validate all three files as one generation before reading any state."""
    i = next((i for i in reversed(range(len(records))) if records[i]["kind"] == "generation"), None)
    if i is None or any(r["kind"] not in {"resume", "done", "approval", "promote", "rejection"}
                        for r in records[i+1:]):
        raise IntegrityError("incomplete generation, cannot safely resume")
    seal = records[i]["payload"].get("checkpoint", {})
    data = {}
    for name in ("pool.json", "used.json", "state.json"):
        path = directory / name
        if not path.is_file() or file_digest(path) != seal.get(name):
            raise IntegrityError(f"checkpoint mismatch: {name}")
        data[name] = json.loads(path.read_text())
    state = data["state.json"]
    attempts = [r["payload"]["k"] for r in records if r["kind"] == "certificate"]
    if state["generation"] != records[i]["payload"]["generation"] or attempts != list(range(1, state["alpha_used"] + 1)):
        raise IntegrityError("checkpoint and certificate history disagree")
    return state, data["pool.json"], {d: set(v) for d, v in data["used.json"].items()}


def model_record(records, tag):
    return next(r["payload"] for r in reversed(records)
                if r["kind"] == "model" and r["payload"]["tag"] == tag)


def load_scorer(directory, records, tag, uid):
    card = next(r["payload"] for r in records if r["kind"] == "operator_card")
    backend = card.get("backend", "neox")
    path = directory / "models" / tag
    A.check_model(path, model_record(records, tag), backend)
    if backend == "memory":
        return memory.Scorer(path, DOMAINS, uid)
    return ReusingScorer(M.load(path), uid=uid)      # model calls are charged for the tokens they have to run


class Run:
    def __init__(self, workdir: str | Path, arm: str = "self", seed: int = 0, scale: str = "small",
                 approval: str = "auto", alpha: float = 0.05, init_rules: dict | None = None, resume: bool = False,
                 backend: str = "neox"):
        if backend not in ("neox", "memory"):
            raise ValueError("unknown backend")
        if arm not in ("self", "frozen") or approval not in ("auto", "human"):
            raise ValueError("arm is self or frozen; approval is auto or human")
        self.dir = Path(workdir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.ledger = Ledger(self.dir / "ledger.jsonl")
        self.pins = {n: VerifierPin.create(n, m.ROOT, m.PIN_FILES) for n, m in DOMAINS.items()}
        self.harness = FilePin.create("axiom-loop", ROOT, HARNESS_FILES)
        pins = {**{n: p.record() for n, p in self.pins.items()}, "harness": self.harness.record()}
        self.scorers: dict[str, Any] = {}
        if resume:
            if not self.ledger.records():
                raise IntegrityError("no run to resume")
            first = next(r["payload"] for r in self.ledger.records() if r["kind"] == "pins")
            if first != json.loads(json.dumps(pins)):
                raise IntegrityError("verifiers or loop code changed since this run started")
            card = next(r["payload"] for r in self.ledger.records() if r["kind"] == "operator_card")
            backend = card.get("backend", "neox")
            self.arm, self.seed, self.approval = card["arm"], card["seed"], card["approval"]
            scale, alpha = card["scale"], card["alpha"]          # a resumed run keeps the settings it started with
            self.state, self.pool, self.used = checkpoint(self.dir, self.ledger.records())
            self.ledger.append("resume", {"after_generation": self.state["generation"]})
        else:
            if self.ledger.records():
                raise ValueError("this workdir already holds a run; pass resume=True to continue it")
            self.arm, self.seed, self.approval = arm, seed, approval
            genes = dict(GENES[scale])
            if backend == "memory":
                genes = {k: v for k, v in genes.items() if k not in ("lr", "steps")}
                genes.update(MEMORY_GENES)
            cert.AlphaSpender(alpha)
            initial = default_rules(init_rules)
            self.state = {"generation": 0, "parent": None, "genes": genes, "streams": {},
                          "alpha_used": 0, "edits": {},
                          "audit": {d: {"accepted": 0, "wrong": 0} for d in DOMAINS}, "elapsed": 0.0}
            self.pool = {**{d: {} for d in DOMAINS}, "self": {}}
            self.used = {d: set() for d in DOMAINS}
            self.ledger.append("pins", pins)
            self.ledger.append("operator_card", {
                **CARD, "version": 2, "arm": arm, "seed": seed, "scale": scale, "approval": approval, "alpha": alpha,
                "rules": initial, "genes": genes, "backend": backend, "budget": SCALES[scale]["budget"],
                "ticks": engine.TICKS, "verify_ticks": {d: m.VERIFY_TICKS for d, m in DOMAINS.items()}})
        self.backend = backend
        self.p = SCALES[scale]
        self.budget = self.p["budget"]
        self.spender = cert.AlphaSpender(alpha, self.state["alpha_used"])
        self.t0 = time.time()

    # -- plumbing ---------------------------------------------------------------------------
    def check(self) -> None:
        for p in self.pins.values():
            p.check()
        self.harness.check()
        self.ledger.verify()

    def elapsed(self) -> float:
        return self.state["elapsed"] + time.time() - self.t0

    def rng(self, *what) -> random.Random:
        return random.Random(int(digest([self.seed, *what])[:12], 16))

    def mdir(self, tag: str) -> Path:
        return self.dir / "models" / tag

    def scorer(self, tag: str | None):
        if tag is None:
            return UNIFORM
        if tag not in self.scorers:
            self.scorers[tag] = load_scorer(self.dir, self.ledger.records(), tag, tag)
        return self.scorers[tag]

    def save_state(self) -> dict:
        self.state["alpha_used"] = self.spender.used
        self.state["elapsed"] = self.elapsed()
        self.t0 = time.time()
        seal = {}
        for name, obj in (("pool.json", self.pool), ("used.json", {d: sorted(v) for d, v in self.used.items()}),
                          ("state.json", self.state)):       # state last: it marks the generation as complete
            tmp = self.dir / (name + ".tmp")
            tmp.write_text(json.dumps(obj))
            seal[name] = file_digest(tmp)
            os.replace(tmp, self.dir / name)
        return seal

    def fresh(self, dom: str, n: int, purpose: str) -> list[dict]:
        """n tasks that this run has never drawn before, for any purpose."""
        mod, out, stream, empty = DOMAINS[dom], [], f"{dom}/{purpose}", 0
        while len(out) < n:
            i = self.state["streams"].get(stream, 0)
            self.state["streams"][stream] = i + 1
            seed = int(digest([self.seed, stream, i])[:8], 16) % (2 ** 31 - 1)
            before = len(out)
            for task in mod.make_tasks(seed, max(4, n - len(out))):
                key = mod.novel_key(task)
                if key not in self.used[dom] and len(out) < n:
                    self.used[dom].add(key)
                    out.append(task)
            empty = empty + 1 if len(out) == before else 0
            if empty >= 50:
                raise RuntimeError(f"{dom}: no unused tasks left to draw")
        return out

    def solve(self, system: dict, dom: str, ctx) -> engine.Result:
        r = system["rules"][dom]
        scorer = self.scorer(system["weights"]) if r["use"] else UNIFORM
        return engine.search(ctx, scorer, r["priority"], r["consult"], self.budget[dom])

    def learn(self, dom: str, task: dict, answer, src: str, gen: int) -> None:
        """A judge-accepted answer becomes a training example, unless the judge is quarantined."""
        mod = DOMAINS[dom]
        key = mod.novel_key(task)
        if key in self.pool[dom]:
            return
        tally = self.state["audit"][dom]
        tally["accepted"] += 1
        tally["wrong"] += not mod.truth(task, answer)        # audit only: the loop never sees which ones
        if audit.quarantined(tally["wrong"], tally["accepted"]):
            return
        self.pool[dom][key] = {"prompt": mod.prompt_text(task), "answer": mod.to_answer(answer), "src": src, "gen": gen}

    def harvest(self, dom: str, ctxs, src: str, gen: int) -> None:
        for c in ctxs:
            answer = next((a for a, ok in c.verdicts.items() if ok), None)
            if answer is not None:
                self.learn(dom, c.task, answer, src, gen)

    # -- steps of a generation ---------------------------------------------------------------
    def collect(self, gen: int, system: dict, n: int) -> dict:
        out = {}
        for dom, mod in DOMAINS.items():
            ctxs = [mod.context(t) for t in self.fresh(dom, n, "collect")]
            res = [self.solve(system, dom, c) for c in ctxs]
            self.harvest(dom, ctxs, "search", gen)
            out[dom] = {"tasks": n, "solved": sum(r.solved for r in res),
                        "mean_cost": float(np.mean([r.cost for r in res])), "audit": dict(self.state["audit"][dom]),
                        "quarantined": audit.quarantined(self.state["audit"][dom]["wrong"],
                                                         self.state["audit"][dom]["accepted"])}
        self.ledger.append("collect", {"generation": gen, **out})
        return out

    def dream(self, gen: int, genes: dict, who: str) -> dict[str, list[dict]]:
        out = {}
        for dom, mod in DOMAINS.items():
            tally = self.state["audit"][dom]
            if audit.quarantined(tally["wrong"], tally["accepted"]):
                out[dom] = []
                continue
            prior = dreams.Prior(mod.GRAMMAR).fit(
                mod.to_local(e["answer"]) for e in self.pool[dom].values() if e["src"] != "dream")
            out[dom] = dreams.make(mod, prior, genes["dreams"], genes["stretch"], self.rng("dream", gen, who, dom),
                                   self.used[dom], set(self.pool[dom]))
        self.ledger.append("dream", {"generation": gen, "for": who, "dreams": genes["dreams"],
                                     "stretch": genes["stretch"],
                                     "made": {d: len(v) for d, v in out.items()},
                                     "stretched": {d: sum(e["stretched"] for e in v) for d, v in out.items()}})
        return out

    def sequences(self, gen: int, who: str, batch: dict[str, list[dict]]) -> list[list[int]]:
        rng = self.rng("bag", gen, who)
        per = {}
        for dom, mod in DOMAINS.items():
            rows = []
            for e in [*self.pool[dom].values(), *batch[dom]]:
                rows.append(vocab.sequence(dom, e["prompt"], e["answer"]))
                rows.append(vocab.bag_sequence(dom, e["prompt"], rng.choice(mod.bag_tokens(e["answer"]))))
            per[dom] = rows
        biggest = max((len(v) for v in per.values()), default=0)
        out = []
        for rows in per.values():
            if rows:
                out += rows * min(5, max(1, biggest // len(rows)))
        own = [vocab.sequence("self", e["prompt"], e["answer"]) for e in self.pool["self"].values()]
        if own and out:
            out += own * max(1, min(30, len(out) // (20 * len(own))))      # about 5% of what the model sees
        return out

    def train(self, gen: int, who: str, parent: str | None, genes: dict, batch, structural: str | None = None) -> str:
        tag = f"g{gen}-{who}"
        if self.backend == "memory":
            t0 = time.perf_counter()
            counts = memory.save(self.mdir(tag), self.pool, batch, genes)
            self.ledger.append("model", {"tag": tag, "sha256": file_digest(self.mdir(tag) / memory.FILE)})
            self.ledger.append("train", {"generation": gen, "tag": tag, "parent": None, "genes": genes,
                                         "backend": "memory", "rows": counts, "seconds": time.perf_counter() - t0})
            return tag
        if parent:
            A.check_model(self.mdir(parent), model_record(self.ledger.records(), parent), self.backend)
        base = M.load(self.mdir(parent)) if parent else M.build(self.seed, vocab_size=vocab.VOCAB)
        if structural:
            base = grow.apply(base, structural, self.seed + gen)
        seqs = self.sequences(gen, who, batch)
        t0 = time.time()
        checkpoint = self.dir / "training" / (tag + ".ckpt")
        child, loss = M.train(base, seqs, steps=genes["steps"], batch=self.p["train_batch"], lr=genes["lr"],
                              seed=int(digest([self.seed, "train", gen, who])[:8], 16), threads=1,
                              checkpoint=checkpoint, resume=checkpoint.exists())
        M.save(child, self.mdir(tag))
        cfg = child.config
        self.ledger.append("model", {"tag": tag, "sha256": file_digest(self.mdir(tag) / "model.safetensors"),
                                     "config_sha256": file_digest(self.mdir(tag) / "config.json")})
        self.ledger.append("train", {"generation": gen, "tag": tag, "parent": parent, "genes": genes,
                                     "structural": structural, "sequences": len(seqs), "loss": loss,
                                     "training_checkpoint_sha256": file_digest(checkpoint) if checkpoint.is_file() else None,
                                     "seconds": time.time() - t0, "layers": cfg.num_hidden_layers,
                                     "mlp": cfg.intermediate_size, "cost_factor": M.cost_factor(cfg)})
        return tag

    def choose_edit(self, gen: int, genes: dict, parent: str | None) -> str | None:
        """Thompson sampling over the edits that are possible right now."""
        edits = {**GENE_EDITS, **MEMORY_EDITS}
        ok = [e for e, (key, _) in edits.items() if key in genes and apply_edit(genes, e) is not None]
        if self.backend == "neox":
            cfg = M.load(self.mdir(parent)).config if parent else M.build(self.seed).config
            ok += [e for e in STRUCTURAL if (cfg.num_hidden_layers < 8 if e == "deepen" else cfg.intermediate_size < 2048)]
        rng = self.rng("edit", gen)
        draws = {e: rng.betavariate(1 + self.state["edits"].get(e, [0, 0])[0],
                                    1 + self.state["edits"].get(e, [0, 0])[1]) for e in ok}
        return max(draws, key=draws.get) if draws else None

    def fingerprint(self, scorer, dom: str) -> str:
        """Two digits describing how good the child's first guess currently is in this project."""
        mod = DOMAINS[dom]
        rows = [e for e in self.pool[dom].values() if e["src"] != "dream"][-16:]
        if not rows:
            return "a0h9"
        ids = mod.GRAMMAR.ids
        hit = ent = 0.0
        for e in rows:
            p = scorer.dist(vocab.prompt_ids(dom, e["prompt"]), ids)
            hit += int(np.argmax(p)) == mod.to_local(e["answer"])[0]
            ent += float(-(p * np.log(p + 1e-12)).sum()) / math.log(len(ids))
        return f"a{min(9, int(10 * hit / len(rows)))}h{min(9, int(10 * ent / len(rows)))}"

    def proposals(self, gen: int, dom: str, gene: str, scorer, incumbent, fp: str) -> list[tuple[tuple, str]]:
        rng = self.rng("propose", gen, dom, gene)
        seen = {rules.signature(tuple(incumbent), gene)}
        out: list[tuple[tuple, str]] = []

        def offer(rule, src, want):
            sig = rules.signature(rule, gene)
            if sig not in seen and sum(s == src for _, s in out) < want:
                seen.add(sig)
                out.append((tuple(rule), src))

        prompt = vocab.prompt_ids("self", f"{gene[0].upper()}{dom[0]}{fp}")
        for _ in range(6 * self.p["n_model"]):
            offer(sample_rule(scorer, prompt, rng), "model", self.p["n_model"])
        for _ in range(6 * self.p["n_prior"]):
            offer(rules.random_rule(rng), "prior", self.p["n_prior"])
        for _ in range(6 * self.p["n_mut"]):
            offer(rules.mutate(tuple(incumbent), rng), "mutation", self.p["n_mut"])
        for rule in rules.steps(tuple(incumbent), gene):          # every small systematic move from here
            offer(rule, "step", 10 ** 6)
        return out

    def rule_round(self, gen: int, tag: str, current: dict, dev: dict[str, list]) -> dict:
        """The child proposes rules for its own use; each proposal is replayed on the development tasks."""
        scorer = self.scorer(tag)
        new = copy.deepcopy(current)
        for dom in DOMAINS:
            ctxs = dev[dom]
            fp = self.fingerprint(scorer, dom)

            scale = self.budget[dom] + 1

            def costs(r, upto=None):
                s = scorer if r["use"] else UNIFORM
                return [engine.search(c, s, r["priority"], r["consult"], self.budget[dom]).cost
                        for c in (ctxs if upto is None else ctxs[:upto])]

            def saved(c, base):
                return sum((b - x) / scale for x, b in zip(c, base))

            base = costs(new[dom])
            race = max(2, len(ctxs) // 3)
            for gene in ("consult", "priority"):
                cands: list[tuple[Any, str]] = self.proposals(gen, dom, gene, scorer, new[dom][gene], fp)
                if gene == "consult":
                    cands.append(("use", "switch"))
                scored = []
                for rule, src in cands:
                    r = dict(new[dom])
                    if rule == "use":
                        r["use"] = not r["use"]
                    else:
                        r[gene] = list(rule)
                        if gene == "consult":
                            r["use"] = True          # a consult rule only means something with the model on
                    c = costs(r, race)               # a clearly worse rule is dropped after a third of the tasks
                    full = saved(c, base) > -0.3
                    if full:
                        c += [engine.search(x, scorer if r["use"] else UNIFORM, r["priority"], r["consult"],
                                            self.budget[dom]).cost for x in ctxs[race:]]
                    scored.append({"rule": rule, "src": src, "saved": saved(c, base), "full": full,
                                   "solved": sum(x <= self.budget[dom] for x in c), "r": r, "costs": c})
                scored.sort(key=lambda s: (not s["full"], -round(s["saved"], 6), len(s["rule"])))
                best = scored[0] if scored and scored[0]["full"] else None
                adopt = bool(best) and best["saved"] >= self.p["min_gain"]
                prompt = f"{gene[0].upper()}{dom[0]}{fp}"
                for s in [s for s in scored if s["rule"] != "use" and s["full"] and s["saved"] >= self.p["min_gain"] / 2][:2]:
                    self.pool["self"][f"{prompt}|{' '.join(s['rule'])}"] = {"prompt": prompt, "answer": rules.to_ids(s["rule"])}
                self.ledger.append("rule_round", {
                    "generation": gen, "domain": dom, "gene": gene, "child": tag, "fingerprint": fp,
                    "incumbent": new[dom][gene], "use": new[dom]["use"], "dev_tasks": len(ctxs),
                    "incumbent_solved": sum(x <= self.budget[dom] for x in base),
                    "proposals": [{"rule": "use switch" if s["rule"] == "use" else rules.render(s["rule"]),
                                   "tokens": None if s["rule"] == "use" else list(s["rule"]), "src": s["src"],
                                   "saved": round(s["saved"], 3), "full": s["full"], "solved": s["solved"]} for s in scored],
                    "chosen": (("use switch" if best["rule"] == "use" else rules.render(best["rule"])) if adopt else None)})
                if adopt:
                    new[dom], base = best["r"], best["costs"]
        return new

    def gate(self, gen: int, cand: dict, base: dict) -> cert.Test:
        """One certificate attempt: candidate system vs current system on fresh tasks, sampling in
        batches until the evidence is in, the attempt is futile, or the cap is reached."""
        k, alpha = self.spender.next()
        test = cert.Test("A", "candidate", "current", k, alpha)
        seen: dict[str, list] = {d: [] for d in DOMAINS}
        solved = {n: {d: [0, 0] for d in DOMAINS} for n in ("candidate", "current")}
        for b in range(self.p["max_batches"]):
            for dom, mod in DOMAINS.items():
                ctxs = [mod.context(t) for t in self.fresh(dom, self.p["batch"], "gate")]
                costs = {"candidate": [self.solve(cand, dom, c).cost for c in ctxs],
                         "current": [self.solve(base, dom, c).cost for c in ctxs]}
                for n in costs:
                    solved[n][dom][0] += sum(x <= self.budget[dom] for x in costs[n])
                    solved[n][dom][1] += len(ctxs)
                test.add(dom, costs["candidate"], costs["current"], self.budget[dom] + 1)
                seen[dom] += ctxs
            if test.decide(last=b == self.p["max_batches"] - 1) != "open":
                break
        self.ledger.append("certificate", {"generation": gen, **test.record(), "solved": solved})
        for dom, ctxs in seen.items():            # after the decision, the gate's tasks become training data
            self.harvest(dom, ctxs, "gate", gen)
        return test

    def review(self, gen: int, old: dict, new: dict, tests: list[cert.Test], grown: str | None) -> str:
        lines = [f"# Review: generation {gen}", "", "## What would change", ""]
        if new["weights"] != old["weights"]:
            lines.append(f"- weights: `{old['weights']}` -> `{new['weights']}`")
        for dom in DOMAINS:
            for gene in ("priority", "consult"):
                a, b = old["rules"][dom][gene], new["rules"][dom][gene]
                if a != b:
                    lines.append(f"- {dom} {gene} rule: `{rules.render(a)}` -> `{rules.render(b)}`")
            if old["rules"][dom]["use"] != new["rules"][dom]["use"]:
                lines.append(f"- {dom}: use the model: {old['rules'][dom]['use']} -> {new['rules'][dom]['use']}")
        for k, v in new["genes"].items():
            if old["genes"][k] != v:
                lines.append(f"- gene {k}: {old['genes'][k]} -> {v}")
        if grown:
            lines.append(f"- model grown: {grown}")
        lines += ["", "## Certificates (fresh tasks, equal compute)", "",
                  "| test | candidate vs baseline | tasks | budgets saved | faster | slower | evidence (log e) | needed | status |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for t in tests:
            r = t.record()
            lines.append(f"| {r['test']} | {r['candidate']} vs {r['baseline']} | {r['pairs']} | {r['saved']:.1f} | "
                         f"{r['wins']} | {r['losses']} | {r['log_e']:.1f} | {r['needed_log_e']:.1f} | {r['status']} |")
        lines += ["", "A = candidate system vs current system. A budget is one task's full compute allowance."]
        path = self.dir / "review" / f"g{gen}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text("\n".join(lines) + "\n")
        return str(path)

    def generation(self) -> dict:
        import fcntl
        with (self.dir / ".worker.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return self._generation()

    def _generation(self) -> dict:
        gen = self.state["generation"] + 1
        self.check()
        records = self.ledger.records()
        last = next((r for r in reversed(records) if r["kind"] == "generation"), None)
        if (last["payload"]["generation"] if last else 0) != self.state["generation"]:
            raise IntegrityError("another worker advanced this run")
        cur = A.system(records)
        s0 = {"weights": cur["weights"], "rules": cur["rules"]}
        genes, parent = self.state["genes"], self.state["parent"]
        self.collect(gen, s0, genes["tasks"])
        d0 = self.dream(gen, genes, "c0")
        c0 = self.train(gen, "c0", parent, genes, d0)
        edit = genes1 = c1 = None
        d1 = {d: [] for d in DOMAINS}
        if self.arm == "self" and gen % self.p["gene_every"] == 0:
            edit = self.choose_edit(gen, genes, parent)
        if edit:
            genes1 = apply_edit(genes, edit)
            new_dreams = edit.startswith(("dreams", "stretch"))
            if new_dreams:
                d1 = self.dream(gen, genes1, "c1")
            c1 = self.train(gen, "c1", parent, genes1, d1 if new_dreams else d0,
                            structural=edit if edit in STRUCTURAL else None)
        dev = {dom: [mod.context(t) for t in self.fresh(dom, self.p["dev"], "dev")] for dom, mod in DOMAINS.items()}
        new_rules = self.rule_round(gen, c0, s0["rules"], dev) if self.arm == "self" else s0["rules"]
        cand = {"weights": c0, "rules": new_rules}

        def saved(system) -> float:              # compute saved against the current system, in task budgets
            return sum((self.solve(s0, dom, c).cost - self.solve(system, dom, c).cost) / (self.budget[dom] + 1)
                       for dom in DOMAINS for c in dev[dom])

        screen = {"candidate": saved(cand)}
        took_edit = False
        if c1:
            edited = {"weights": c1, "rules": new_rules}
            screen["edited"] = saved(edited)
            took_edit = screen["edited"] - screen["candidate"] >= self.p["gene_gain"]
            self.state["edits"].setdefault(edit, [0, 0])[0 if took_edit else 1] += 1
            if took_edit:                        # genes only shape future candidates, so they move without a certificate
                cand, self.state["genes"] = edited, genes1
        for dom in DOMAINS:
            self.harvest(dom, dev[dom], "dev", gen)
        promising = screen["edited" if took_edit else "candidate"] >= self.p["screen"]
        self.ledger.append("screen", {"generation": gen, "saved_on_dev": screen, "dev_tasks": sum(map(len, dev.values())),
                                      "edit": edit, "edit_taken": took_edit, "genes": self.state["genes"],
                                      "rules_changed": new_rules != s0["rules"], "tested": promising})
        test = self.gate(gen, cand, s0) if promising else None
        certified = bool(test) and test.status == "certified"
        if certified:
            new = {"weights": cand["weights"], "rules": cand["rules"], "genes": self.state["genes"]}
            artifact = model_record(self.ledger.records(), new["weights"])
            A.check_model(self.mdir(new["weights"]), artifact, self.backend)
            payload = {**new, "backend": self.backend, "generation": gen, "gated_against": A.system_id(cur), "tests": [test.k],
                       "edit": edit if took_edit else None, "elapsed": self.elapsed(),
                       "model_sha256": artifact["sha256"]}
            if "config_sha256" in artifact:
                payload["config_sha256"] = artifact["config_sha256"]
            if self.approval == "auto":
                self.ledger.append("promote", {**payload, "by": "gate"})
            else:
                grown = edit if took_edit and edit in STRUCTURAL else None
                self.ledger.append("pending", {**payload, "tag": f"g{gen}",
                                               "review": self.review(gen, cur, new, [test], grown)})
        for d in DOMAINS:                        # this generation's practice tasks join the pool
            for e in [*d0[d], *d1[d]]:
                self.pool[d][e["key"]] = {"prompt": e["prompt"], "answer": e["answer"], "src": "dream", "gen": gen}
            extra = len(self.pool[d]) - self.p["pool_cap"]
            for k in [k for k, e in self.pool[d].items() if e["src"] == "dream"][:max(0, extra)]:
                del self.pool[d][k]
        self.state["parent"] = cand["weights"]   # training continues from the newest child
        keep = {self.state["parent"], A.system(self.ledger.records())["weights"]}
        for tag in [t for t in self.scorers if t not in keep]:
            self.scorers.pop(tag).close()
        self.state["generation"] = gen
        report = {"generation": gen, "edit": edit, "edit_taken": took_edit, "saved_on_dev": screen,
                  "test": test.status if test else "not promising", "adopted": certified and self.approval == "auto", "elapsed": self.elapsed()}
        self.ledger.append("generation", {**report, "checkpoint": self.save_state()})
        return report

    def run(self, minutes: float | None = None, generations: int | None = None) -> None:
        while True:
            if generations is not None and self.state["generation"] >= generations:
                break
            if minutes is not None and self.elapsed() >= minutes * 60:
                break
            print(json.dumps(self.generation(), default=str), flush=True)
        cur = A.system(self.ledger.records())
        self.ledger.append("done", {"system": A.system_id(cur), "weights": cur["weights"],
                                    "pending": sorted(A.pending2(self.ledger.records())),
                                    "certificate_tests_used": self.spender.used, "elapsed": self.elapsed()})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--arm", default="self", choices=["self", "frozen"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--scale", default="small", choices=list(SCALES))
    ap.add_argument("--minutes", type=float)
    ap.add_argument("--generations", type=int)
    ap.add_argument("--approval", default="auto", choices=["auto", "human"])
    ap.add_argument("--alpha", type=float, default=0.05, help="lifetime chance of any false certificate")
    ap.add_argument("--rules", help='starting rules as JSON, e.g. {"nnps": {"consult": ["-", "1", "d"]}}')
    ap.add_argument("--backend", choices=["neox", "memory"], default="neox")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    if a.minutes is None and a.generations is None:
        ap.error("give --minutes or --generations")
    Run(a.workdir, a.arm, a.seed, a.scale, a.approval, a.alpha, json.loads(a.rules) if a.rules else None,
        a.resume, a.backend).run(a.minutes, a.generations)


if __name__ == "__main__":
    main()
