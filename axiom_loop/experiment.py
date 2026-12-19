"""Does self-rewriting pay for itself? A pre-registered comparison at equal compute.

    python -m axiom_loop.experiment launch OUT --arms self,frozen-hand --seeds 0,1 --minutes 20
    python -m axiom_loop.experiment final OUT

``launch`` writes the plan (hypothesis, metric, test) to OUT/preregistration.json before any run
starts, then runs every arm for the same wall-clock time, two processes at a time.

``final`` draws test tasks that no arm of that seed has ever seen and scores, on the same tasks
and at the same per-task compute budget:

  each arm's final certified system
  blind search with the default rule, and blind search with a priority rule tuned for it
  a tight enumerator (no engine overhead) given the same real time per task

and reports paired exact sign tests, plus the real time each system took (a check on the cost
model) and how the self arm's certified systems improved over the run.
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

from . import approval as A
from . import engine, rsi, rules
from . import model as M
from .core import Ledger, binom_tail, digest

TICK_SPREAD = 1.5        # two systems are comparable in ticks if their tick rates differ by at most this factor

ARMS = {
    "self": {"arm": "self", "rules": None},
    "neox": {"arm": "self", "rules": None, "backend": "neox"},
    "frozen": {"arm": "frozen", "rules": None},
    # the best fixed design written down before any run: test complete answers early, ask the model once
    "frozen-hand": {"arm": "frozen", "rules": {d: {"priority": ["-", "L", "*", "2", "*", "2", "o"],
                                                   "consult": ["-", "1", "d"]} for d in rsi.DOMAINS}},
}
PLAN = {
    "question": "At equal wall-clock time, does the loop that rewrites its own rules and genes end with a better "
                "certified system than the same loop with rules and genes fixed?",
    "primary": "mean compute cost per task (ticks to a judge-accepted answer, unsolved = the whole budget) of the "
               "self arm's system at the deadline vs each control's, on the same fresh test tasks, pooled over "
               "projects; one-sided paired sign-flip test on the per-task saving, alpha 0.05, per seed",
    "also_reported": "tasks solved within the budget (exact McNemar test) and how often each system is the faster one",
    "note": "two earlier launches were stopped before any final scoring and their ledgers kept. The first (5 min) "
            "used a wins-vs-losses test for the loop's certificates, which punished a few milliseconds of model "
            "overhead on easy tasks as hard as it rewarded solving a task nothing else solved. The second (14 min) "
            "opened up to four tests per generation and capped each at 240 task pairs, so both arms kept just "
            "missing a bar that every failed attempt raised; now a generation opens at most one test, only when "
            "development tasks look promising, and a promising test may sample up to 480 pairs",
    "controls": ["frozen: same loop, default rules", "frozen-hand: same loop, hand-written rules",
                 "blind: no model, default rule", "blind-tuned: no model, priority rule tuned for it",
                 "tight enumerator at equal real time"],
    "secondary": ["number and kind of certified self-rewrites", "model-proposed vs prior-proposed rules on dev tasks",
                  "real seconds per task vs modelled ticks"],
    "stopping": "every arm runs for the same number of minutes; the system at the end is the one scored",
}


def launch(out: Path, arms: list[str], seeds: list[int], minutes: float, parallel: int = 2,
           backend: str = "neox") -> None:
    out.mkdir(parents=True, exist_ok=True)
    if not arms or len(set(arms)) != len(arms) or set(arms) - ARMS.keys() or len(set(seeds)) != len(seeds):
        raise ValueError("invalid or duplicate experiment arm or seed")
    if parallel < 1 or not np.isfinite(minutes) or minutes <= 0 or not seeds:
        raise ValueError("invalid experiment length or parallelism")
    backends = {a: ARMS[a].get("backend", backend) for a in arms}
    plan = {**PLAN, "backends": backends, "arms": arms, "seeds": seeds, "minutes": minutes, "budget": rsi.SCALES["small"]["budget"],
            "written": time.time()}
    if "neox" in arms:
        plan["question"] = "At equal training time, how does the selected self arm compare with self-rewriting NeoX?"
        plan["controls"] = ["neox: self-rewriting NeoX", *plan["controls"]]
    with (out / "preregistration.json").open("x") as f:
        json.dump(plan, f, indent=1)
    failed = []
    jobs = [(arm, seed) for seed in seeds for arm in arms]
    running: list[tuple[subprocess.Popen, str]] = []
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    while jobs or running:
        while jobs and len(running) < parallel:
            arm, seed = jobs.pop(0)
            name = f"{arm}-s{seed}"
            cmd = [sys.executable, "-m", "axiom_loop.rsi", "--workdir", str(out / name), "--arm", ARMS[arm]["arm"],
                   "--seed", str(seed), "--minutes", str(minutes), "--backend", backends[arm]]
            if ARMS[arm]["rules"]:
                cmd += ["--rules", json.dumps(ARMS[arm]["rules"])]
            with (out / f"{name}.log").open("x") as log:
                running.append((subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env), name))
            print("started", name, flush=True)
        time.sleep(5)
        for proc, name in list(running):
            if proc.poll() is not None:
                print("finished", name, "exit", proc.returncode, flush=True)
                running.remove((proc, name))
                if proc.returncode:
                    failed.append(name)
    if failed:
        raise RuntimeError(f"experiment arms failed: {failed}")


# -- scoring -----------------------------------------------------------------------------------
def solve(system: dict, scorer, dom: str, ctx, budget: float) -> engine.Result:
    r = system["rules"][dom]
    return engine.search(ctx, scorer if (r["use"] and system["weights"]) else rsi.UNIFORM, r["priority"], r["consult"],
                         budget)


def tune_blind(seed: int, budget: dict, n_dev: int = 20, n_rules: int = 24) -> dict:
    """Give blind search its best priority rule: fixed sensible candidates plus random ones, scored on dev tasks."""
    rng = random.Random(seed)
    cands = [("L",), ("-", "L", "o"), ("-", "L", "*", "2", "o"), ("-", "L", "*", "2", "*", "2", "o"),
             ("+", "L", "d"), ("-", "d", "o"), ("-", "U", "*", "2", "o")]
    seen = {rules.signature(c, "priority") for c in cands}
    while len(cands) < n_rules:
        r = rules.random_rule(rng)
        if rules.signature(r, "priority") not in seen:
            seen.add(rules.signature(r, "priority"))
            cands.append(r)
    out = rsi.default_rules()
    for dom, mod in rsi.DOMAINS.items():
        ctxs = [mod.context(t) for t in mod.make_tasks(900_000 + seed, n_dev)]
        scores = []
        for c in cands:
            costs = [engine.search(x, rsi.UNIFORM, c, ("1",), budget[dom]).cost for x in ctxs]
            scores.append((sum(x <= budget[dom] for x in costs), -float(np.mean(costs)), c))
        out[dom]["priority"] = list(max(scores)[2])
    return out


def tight(dom: str, ctx, seconds: float) -> bool:
    """Plain generate-and-test in the shortest-first order, with a real stopwatch and no engine overhead."""
    end = time.perf_counter() + seconds
    if dom == "nnps":
        for n in range(1, 6):
            for prog in itertools.product(range(24), repeat=n):
                if ctx.verify((*prog, 24)):
                    return time.perf_counter() <= end
                if time.perf_counter() > end:
                    return False
        return False
    mod = rsi.DOMAINS[dom]
    for tree in mod._au().grammar(7):                 # the project's own enumeration, as far as it goes
        if ctx.verify(mod.to_local(mod.from_tree(tree))):
            return time.perf_counter() <= end
        if time.perf_counter() > end:
            return False
    return False


def system_at(records: list[dict], seconds: float) -> dict:
    """The certified system an arm had when the clock ran out (a generation in flight does not count)."""
    kept = [r for r in records if r["kind"] != "promote" or r["payload"]["elapsed"] <= seconds]
    return A.system(kept)


def final(out: Path, n_test: int = 100) -> dict[str, Any]:
    plan = json.loads((out / "preregistration.json").read_text())
    if n_test <= 0:
        raise ValueError("need a positive number of test tasks")
    budget = plan["budget"]
    limit = plan["minutes"] * 60
    report: dict[str, Any] = {"plan_sha256": digest(plan), "seeds": {}}
    for seed in plan["seeds"]:
        runs = {arm: out / f"{arm}-s{seed}" for arm in plan["arms"]}
        ledgers = {arm: Ledger(p / "ledger.jsonl").records() for arm, p in runs.items()}     # verifies each chain
        used = {d: set() for d in rsi.DOMAINS}
        for arm, p in runs.items():
            records = ledgers[arm]
            if not records or records[-1]["kind"] != "done":
                raise ValueError(f"{arm} did not finish")
            if "backends" in plan:
                card = next(r["payload"] for r in records if r["kind"] == "operator_card")
                if (card["backend"] != plan["backends"][arm] or card["seed"] != seed
                        or card["budget"] != budget or card["arm"] != ARMS[arm]["arm"]):
                    raise ValueError(f"{arm} does not match the plan")
                _, _, drawn = rsi.checkpoint(p, records)
            else:
                drawn = json.loads((p / "used.json").read_text())
            for d, keys in drawn.items():
                used[d] |= set(keys)
        tasks = {}
        for dom, mod in rsi.DOMAINS.items():
            got, i = [], 0
            while len(got) < n_test:
                for t in mod.make_tasks(int(digest(["final", seed, dom, i])[:8], 16) % (2 ** 31 - 1), n_test):
                    k = mod.novel_key(t)
                    if k not in used[dom] and len(got) < n_test:
                        used[dom].add(k)
                        got.append(t)
                i += 1
            tasks[dom] = got
        systems: dict[str, tuple[dict, Any]] = {}
        scorers = []
        for arm, recs in ledgers.items():
            s = system_at(recs, limit)
            sc = (rsi.load_scorer(runs[arm], recs, s["weights"], arm) if s["weights"] else rsi.UNIFORM)
            scorers.append(sc)
            systems[arm] = (s, sc)
        systems["blind"] = ({"weights": None, "rules": rsi.default_rules()}, rsi.UNIFORM)
        systems["blind-tuned"] = ({"weights": None, "rules": tune_blind(seed, budget)}, rsi.UNIFORM)
        # how the self arm's certified systems improved over the run
        steps = []
        if "self" in ledgers:
            for r in ledgers["self"]:
                if r["kind"] == "promote" and r["payload"]["elapsed"] <= limit:
                    p = r["payload"]
                    name = f"self@g{p['generation']}"
                    sc = rsi.load_scorer(runs["self"], ledgers["self"], p["weights"], name)
                    scorers.append(sc)
                    systems[name] = ({"weights": p["weights"], "rules": p["rules"]}, sc)
                    steps.append({"name": name, "generation": p["generation"], "minutes": p["elapsed"] / 60,
                                  "edit": p.get("edit"), "rules": {d: {g: (rules.render(v) if g != "use" else v)
                                                                       for g, v in p["rules"][d].items()} for d in p["rules"]},
                                  "genes": p["genes"]})
        costs: dict[str, dict[str, list[float]]] = {}
        walls: dict[str, dict[str, list[float]]] = {}
        secs: dict[str, float] = {}
        audit = {}
        for name, (s, sc) in systems.items():
            # Never time one system on another system's cached verdicts.
            results = {}
            walls[name] = {}
            for dom, mod in rsi.DOMAINS.items():
                results[dom] = []
                walls[name][dom] = []
                for t in tasks[dom]:
                    c = mod.context(t)
                    if isinstance(sc, M.Scorer):
                        sc.cache.clear()
                    t0 = time.perf_counter()
                    results[dom].append(solve(s, sc, dom, c, budget[dom]))
                    walls[name][dom].append(time.perf_counter() - t0)
            costs[name] = {d: [r.cost for r in rows] for d, rows in results.items()}
            secs[name] = sum(map(sum, walls[name].values()))
            audit[name] = {
                d: {"correct": sum(r.solved and rsi.DOMAINS[d].truth(t, r.answer)
                                   for t, r in zip(tasks[d], rows)),
                    "retrieved": sum(r.retrieved for r in rows),
                    "verifies": sum(r.verifies for r in rows), "forwards": sum(r.forwards for r in rows)}
                for d, rows in results.items()}
        # did the self arm only solve test tasks whose prompt it had already trained on?
        seen_prompt = {}
        if "self" in systems:
            sys_self, scorer = systems["self"]
            if scorer.name == "memory":
                path = runs["self"] / "models" / sys_self["weights"] / rsi.memory.FILE
                trained = {d: {row[0] for row in rows} for d, rows in json.loads(path.read_text())["rows"].items()}
            elif sys_self["weights"]:
                pool = json.loads((runs["self"] / "pool.json").read_text())
                trained = {d: {e["prompt"] for e in rows.values()} for d, rows in pool.items()}
            else:
                trained = {}
            for dom, mod in rsi.DOMAINS.items():
                prompts = trained.get(dom, set()) if sys_self["rules"][dom]["use"] else set()
                old_ = [mod.prompt_text(t) in prompts for t in tasks[dom]]
                ok = [x <= budget[dom] for x in costs["self"][dom]]
                seen_prompt[dom] = {"prompt_trained_on": [sum(o and k for o, k in zip(old_, ok)), sum(old_)],
                                    "prompt_new": [sum((not o) and k for o, k in zip(old_, ok)), len(old_) - sum(old_)]}
        tight_solved = {d: sum(tight(d, m.context(t), budget[d] / 1e6) for t in tasks[d])
                        for d, m in rsi.DOMAINS.items()}
        table = {}
        for name in systems:
            table[name] = {dom: sum(x <= budget[dom] for x in costs[name][dom]) for dom in rsi.DOMAINS}
            table[name]["ticks_s"] = sum(min(x, budget[dom]) for dom in rsi.DOMAINS for x in costs[name][dom]) / 1e6
            table[name]["real_s"] = secs[name]
            # A tick is meant to be a microsecond. Systems with different rates are not comparable in ticks.
            table[name]["ticks_per_microsecond"] = table[name]["ticks_s"] / max(secs[name], 1e-9)
        paired = {}
        flips = np.random.default_rng(seed).choice([-1.0, 1.0], size=(20000, n_test * len(rsi.DOMAINS)))
        for other in systems:
            if other == "self" or "self" not in systems:
                continue
            d = np.array([(b - a) / (budget[dom] + 1) for dom in rsi.DOMAINS
                          for a, b in zip(costs["self"][dom], costs[other][dom])])       # saving per task, in budgets
            wins, losses = int((d > 0).sum()), int((d < 0).sum())
            only_self = sum(a <= budget[dom] < b for dom in rsi.DOMAINS for a, b in zip(costs["self"][dom], costs[other][dom]))
            only_other = sum(b <= budget[dom] < a for dom in rsi.DOMAINS for a, b in zip(costs["self"][dom], costs[other][dom]))
            paired[other] = {"budgets_saved": float(d.sum()),
                             "p_mean_cost_lower": float((1 + ((flips * d).sum(1) >= d.sum() - 1e-12).sum()) / (len(flips) + 1)),
                             "solved_only_by_self": only_self, "solved_only_by_other": only_other,
                             "p_solves_more": binom_tail(only_self, only_self + only_other),
                             "faster": wins, "slower": losses, "p_faster_more_often": binom_tail(wins, wins + losses),
                             "saved_by_domain": {dom: float(sum((b - a) / (budget[dom] + 1) for a, b in
                                                                zip(costs["self"][dom], costs[other][dom])))
                                                 for dom in rsi.DOMAINS}}
            # The same paired test on the stopwatch. It depends on the host and its load, so it is a
            # cross-check on the tick result, never the pre-registered test.
            w = np.array([b - a for dom in rsi.DOMAINS for a, b in zip(walls["self"][dom], walls[other][dom])])
            rates = sorted(table[n]["ticks_per_microsecond"] for n in ("self", other))
            paired[other].update({
                "wall_seconds_saved": float(w.sum()),
                "p_wall_lower": float((1 + ((flips * w).sum(1) >= w.sum() - 1e-12).sum()) / (len(flips) + 1)),
                "ticks_comparable": bool(rates[1] <= TICK_SPREAD * rates[0])})
        final_systems = {arm: {"weights": s["weights"], "genes": s.get("genes"),
                               "rules": {d: {g: (rules.render(v) if g != "use" else v) for g, v in s["rules"][d].items()}
                                         for d in s["rules"]}} for arm, (s, _) in systems.items() if "@" not in arm}
        generations = {arm: max((r["payload"]["generation"] for r in recs if r["kind"] == "generation"), default=0)
                       for arm, recs in ledgers.items()}
        certs = {arm: {"tests": sum(r["kind"] == "certificate" for r in recs),
                       "certified": sum(r["kind"] == "certificate" and r["payload"]["status"] == "certified" for r in recs),
                       "promotions": sum(r["kind"] == "promote" for r in recs)} for arm, recs in ledgers.items()}
        report["seeds"][str(seed)] = {"n_test": n_test, "audit": audit, "solved": table,
                                      "tasks_sha256": digest(tasks), "tight_enumerator": tight_solved,
                                      "paired_self_vs": paired,
                                      "systems": final_systems, "self_steps": steps, "generations": generations,
                                      "self_solved_by_prompt_novelty": seen_prompt,
                                      "certificates": certs}
        for sc in scorers:
            sc.close()
        print(json.dumps({"seed": seed, "solved": table, "tight": tight_solved,
                          "paired": {k: (round(v["budgets_saved"], 1), v["p_mean_cost_lower"], v["solved_only_by_self"],
                                         v["solved_only_by_other"]) for k, v in paired.items()}}), flush=True)
    (out / "results.json").write_text(json.dumps(report, indent=1, default=str))
    return report


def proposal_quality(out: Path) -> dict[str, Any]:
    """Within each rule round: how did rules sampled from the model do against random and mutated ones?"""
    rows: dict[str, list[int]] = {}
    by_gen: dict[int, dict[str, list[int]]] = {}
    for led in sorted(out.glob("self-s*/ledger.jsonl")):
        for r in Ledger(led).records():
            if r["kind"] != "rule_round":
                continue
            for p in r["payload"]["proposals"]:
                if p["src"] == "switch":
                    continue
                net = p["saved"]
                rows.setdefault(p["src"], []).append(net)
                by_gen.setdefault(r["payload"]["generation"], {}).setdefault(p["src"], []).append(net)
    summary = {src: {"n": len(v), "beat_incumbent": sum(x > 0.05 for x in v), "mean_saved": float(np.mean(v))}
               for src, v in rows.items()}
    trend = {g: {src: [sum(x > 0.05 for x in v), len(v)] for src, v in d.items()} for g, d in sorted(by_gen.items())}
    # From generation 2 on the model has trained on rules that worked for it. (In generation 1 it has
    # not, and the starting rule is so costly that almost anything beats it.)
    later: dict[str, list[int]] = {}
    for g, d in by_gen.items():
        if g >= 2:
            for src, v in d.items():
                hit = later.setdefault(src, [0, 0])
                hit[0] += sum(x > 0.05 for x in v)
                hit[1] += len(v)
    out = {"overall": summary, "beat_incumbent_by_generation": trend, "from_generation_2": later}
    if "model" in later and "prior" in later:
        from scipy.stats import fisher_exact
        (m_hit, m_n), (p_hit, p_n) = later["model"], later["prior"]
        out["model_vs_prior_fisher_p"] = float(fisher_exact([[m_hit, m_n - m_hit], [p_hit, p_n - p_hit]],
                                                            alternative="greater")[1])
    return out


# -- a reference that was not part of the plan: the NNPS project's own learned proposer ---------------
class ProjectMLP:
    """proposers.MLPProposer (the NNPS project's neural baseline) behind the engine's scorer interface."""
    is_model, uid, factor = True, "project-mlp", 1.0

    def __init__(self, prop):
        self.prop = prop

    def dist(self, ids, allowed):
        from . import vocab
        feat = [int(vocab.TOKENS[i]) for i in ids[2:17]]              # the 15 feature digits of the prompt
        z = self.prop.root(feat)
        for depth, tok in enumerate(ids[18:]):
            z = self.prop.child(z, depth, vocab.NNPS_IDS.index(tok))
        return self.prop.probs(z, len(ids) - 18)[0]                   # 24 primitives then END: the engine's order


def _nnps_test_tasks(out: Path, plan: dict, seed: int, n_test: int) -> list[dict]:
    """The same NNPS test tasks ``final`` draws for this seed (same seeds, same exclusions)."""
    used: set[str] = set()
    for arm in plan["arms"]:
        used |= set(json.loads((out / f"{arm}-s{seed}" / "used.json").read_text())["nnps"])
    mod, got, i = rsi.DOMAINS["nnps"], [], 0
    while len(got) < n_test:
        for t in mod.make_tasks(int(digest(["final", seed, "nnps", i])[:8], 16) % (2 ** 31 - 1), n_test):
            k = mod.novel_key(t)
            if k not in used and len(got) < n_test:
                used.add(k)
                got.append(t)
        i += 1
    return got


def mlp_baseline(out: Path, n_test: int = 100, n_train: int = 20000, n_val: int = 2000) -> dict[str, Any]:
    """The project's MLP proposer, trained the project's way on generator-labelled tasks (information the
    loop never gets), consulted at every step, and charged its own measured cost per call."""
    plan = json.loads((out / "preregistration.json").read_text())
    budget = plan["budget"]["nnps"]
    mod = rsi.DOMAINS["nnps"]
    dsl, proposers = mod._import()
    report = {}
    for seed in plan["seeds"]:
        t0 = time.time()
        prop = proposers.MLPProposer(hidden=(256, 256), seed=seed)
        epochs = len(prop.fit(dsl.make_dataset(n_train, "idiom", 7001 + 10 * seed),
                              dsl.make_dataset(n_val, "idiom", 7002 + 10 * seed)))
        fit_s = time.time() - t0
        scorer = ProjectMLP(prop)
        dev = [mod.context(t) for t in mod.make_tasks(910_000 + seed, 30)]
        rng = random.Random(seed)
        probe = [dev[0].prompt + [rng.choice(mod.GRAMMAR.ids[:-1]) for _ in range(rng.randrange(5))] for _ in range(3000)]
        t0 = time.perf_counter()
        for ids in probe:
            scorer.dist(ids, mod.GRAMMAR.ids)
        call_us = (time.perf_counter() - t0) / len(probe) * 1e6
        costs = {**engine.TICKS, "fwd0": call_us, "fwd_tok": 0.0}
        best = max(((sum(engine.search(c, scorer, pri, ("1",), budget, costs=costs).solved for c in dev), pri)
                    for pri in (("L",), ("-", "L", "o"), ("-", "L", "*", "2", "o"), ("-", "L", "*", "2", "*", "2", "o"))),
                   key=lambda x: x[0])[1]
        tasks = _nnps_test_tasks(out, plan, seed, n_test)
        t0 = time.perf_counter()
        res = [engine.search(mod.context(t), scorer, best, ("1",), budget, costs=costs) for t in tasks]
        real_s = time.perf_counter() - t0
        report[str(seed)] = {"n_train": n_train, "epochs": epochs, "fit_seconds": fit_s, "params": prop.n_params(),
                             "microseconds_per_call": call_us, "priority": rules.render(best),
                             "solved": sum(r.solved for r in res), "n_test": n_test,
                             "ticks_s": sum(min(r.cost, budget) for r in res) / 1e6, "real_s": real_s,
                             "costs": [r.cost for r in res]}
        print(json.dumps({k: v for k, v in report[str(seed)].items() if k != "costs"}), flush=True)
    (out / "mlp_baseline.json").write_text(json.dumps(report, indent=1))
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("launch")
    a.add_argument("out")
    a.add_argument("--backend", choices=["memory", "neox"], default="neox")
    a.add_argument("--arms", default="self,frozen-hand")
    a.add_argument("--seeds", default="0,1")
    a.add_argument("--minutes", type=float, default=20)
    b = sub.add_parser("final")
    b.add_argument("out")
    b.add_argument("--tests", type=int, default=100)
    c = sub.add_parser("mlp")
    c.add_argument("out")
    args = ap.parse_args()
    if args.cmd == "mlp":
        mlp_baseline(Path(args.out))
        return
    if args.cmd == "launch":
        launch(Path(args.out), args.arms.split(","), [int(s) for s in args.seeds.split(",")], args.minutes, backend=args.backend)
    else:
        report = final(Path(args.out), args.tests)
        report["proposal_quality"] = proposal_quality(Path(args.out))
        (Path(args.out) / "results.json").write_text(json.dumps(report, indent=1, default=str))
        print(json.dumps(report["proposal_quality"], indent=1))


if __name__ == "__main__":
    main()
