"""Score an experiment's systems at equal wall-clock time per task.

    python -m axiom_loop.equal_time EXPERIMENT OUT [--tests 100] [--calibration 20]

`experiment final` gives every system the same number of ticks. A tick is meant to be a
microsecond, but what it buys differs between kinds of search (scripts/calibrate.py), so
equal ticks are not equal time. This command keeps the pinned engine and scores by the
stopwatch instead: a task counts as solved when the judge accepts an answer within the
allowance of real time, the experiment's budget read as microseconds. Ticks only cap a
search. The cap starts a quarter above what the system's measured rate needs for the allowance and
is doubled until the search is solved, has used its allowance or has nothing left to try.

Systems: blind search with the default rule and with a rule tuned for its own share of
ticks, the plain shortest-first enumerator that runs outside the engine, each arm's
certified system as it ran, the same systems with the prompt-reusing scorer, and the self
arm's weights consulted at every step, with and without reuse. The plan is written before
any test task is drawn. Results depend on the machine and its load: run it alone on a quiet
machine.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from . import experiment, model as M, rsi, rules
from .core import Ledger, binom_tail, digest
from .representation.reuse import PlainScorer, ReusingScorer

QUESTION = ("At equal wall-clock time per task, does the self arm's certified system solve more fresh tasks "
            "than search without a model: the engine's blind search with a tuned rule, and a plain enumerator?")
TIGHT = "plain enumerator"


def _seed_of(*parts) -> int:
    return int(digest(list(parts))[:8], 16) % (2 ** 31 - 1)


def fresh_tasks(mod, used, n, *label):
    """n tasks whose keys are not in `used`, from a stream named by the label. Their keys are added to `used`."""
    got, i = [], 0
    while len(got) < n:
        for task in mod.make_tasks(_seed_of(*label, i), n):
            key = mod.novel_key(task)
            if key not in used and len(got) < n:
                used.add(key)
                got.append(task)
        i += 1
    return got


def _run(system, scorer, dom, task, budget):
    if isinstance(scorer, M.Scorer):
        scorer.cache.clear()
    context = rsi.DOMAINS[dom].context(task)
    start = time.perf_counter()
    result = experiment.solve(system, scorer, dom, context, budget)
    return result, time.perf_counter() - start


def rate(system, scorer, dom, tasks, budget, repeats=2):
    """Ticks charged per microsecond of wall-clock time, over cold searches at the nominal budget."""
    spent = wall = 0.0
    for task in tasks:
        runs = [_run(system, scorer, dom, task, budget) for _ in range(repeats)]
        spent += runs[0][0].spent
        wall += min(seconds for _, seconds in runs)
    return spent / (wall * 1e6)


def timed(system, scorer, dom, task, allowance, cap, ceiling=5e7):
    """Search until solved, out of time or out of candidates. Returns (solved in time, seconds, cap used)."""
    while True:
        result, seconds = _run(system, scorer, dom, task, cap)
        exhausted = not result.solved and result.spent < 0.9 * cap
        if result.solved or seconds >= allowance or exhausted or cap >= ceiling:
            return bool(result.solved and seconds <= allowance), seconds, cap
        cap *= 2


def _two_sided(only_a, only_b):
    return min(1.0, 2 * binom_tail(max(only_a, only_b), only_a + only_b)) if only_a + only_b else 1.0


def evaluate(experiment_dir: Path, out: Path, n_test: int = 100, n_calibration: int = 20) -> dict:
    plan = json.loads((experiment_dir / "preregistration.json").read_text())
    if n_test <= 0 or n_calibration <= 0:
        raise ValueError("need positive numbers of tasks")
    nominal = plan["budget"]
    limit = plan["minutes"] * 60
    out.mkdir(parents=True, exist_ok=False)
    report = {"experiment": digest(plan), "question": QUESTION, "allowance_microseconds": nominal, "seeds": {}}
    for seed in plan["seeds"]:
        runs = {arm: experiment_dir / f"{arm}-s{seed}" for arm in plan["arms"]}
        ledgers = {arm: Ledger(path / "ledger.jsonl").records() for arm, path in runs.items()}
        used = {dom: set() for dom in rsi.DOMAINS}
        for arm, path in runs.items():
            if "backends" in plan:
                _, _, drawn = rsi.checkpoint(path, ledgers[arm])
            else:
                drawn = json.loads((path / "used.json").read_text())
            for dom, keys in drawn.items():
                used[dom] |= set(keys)
        for dom, mod in rsi.DOMAINS.items():                    # leave the original test tasks alone too
            fresh_tasks(mod, used[dom], n_test, "final", seed, dom)
        calibration = {dom: fresh_tasks(mod, used[dom], n_calibration, "equal-time-calibration", seed, dom)
                       for dom, mod in rsi.DOMAINS.items()}

        systems, scorers = {}, []
        default = rsi.default_rules()
        systems["blind"] = ({"weights": None, "rules": default}, rsi.UNIFORM)
        for arm, records in ledgers.items():
            system = experiment.system_at(records, limit)
            if not system["weights"]:
                continue
            plain = rsi.load_scorer(runs[arm], records, system["weights"], arm)       # checked against the ledger
            scorers.append(plain)
            systems[arm] = (system, plain)
            if not isinstance(plain, M.Scorer):
                continue                                         # only the NeoX scorer has a prefix to reuse
            model = M.load(runs[arm] / "models" / system["weights"])
            reusing = ReusingScorer(model, uid=f"{arm}+reuse")
            scorers.append(reusing)
            systems[f"{arm}+reuse"] = (system, reusing)
            if arm == "self":
                every = {"weights": system["weights"], "rules": default}
                step, step_reusing = PlainScorer(model, uid="every-step"), ReusingScorer(model, uid="every-step+reuse")
                scorers += [step, step_reusing]
                systems["model at every step"] = (every, step)
                systems["model at every step+reuse"] = (every, step_reusing)
        reuse_info = next(({"exact": s.reuse, "rewind": s.rewind} for s in scorers if isinstance(s, ReusingScorer)), None)

        rates = {name: {dom: rate(system, scorer, dom, calibration[dom], nominal[dom]) for dom in rsi.DOMAINS}
                 for name, (system, scorer) in systems.items()}
        # Blind search gets its best rule for the ticks its allowance really buys.
        tuned = {"weights": None, "rules": experiment.tune_blind(
            seed, {dom: nominal[dom] * rates["blind"][dom] for dom in rsi.DOMAINS})}
        systems["blind-tuned"] = (tuned, rsi.UNIFORM)
        rates["blind-tuned"] = {dom: rate(tuned, rsi.UNIFORM, dom, calibration[dom], nominal[dom]) for dom in rsi.DOMAINS}
        caps = {name: {dom: max(nominal[dom], 1.25 * nominal[dom] * rates[name][dom]) for dom in rsi.DOMAINS}
                for name in systems}

        registered = {"question": QUESTION, "primary": "tasks solved within the allowance of real time by 'self' "
                      "against 'blind-tuned' and against the plain enumerator, exact two-sided McNemar tests over "
                      "both projects", "seed": seed,
                      "plain_enumerator": "experiment.tight: shortest-first generate and test with a stopwatch, "
                                          "outside the engine",
                      "tests_per_project": n_test, "allowance_microseconds": nominal,
                      "ticks_per_microsecond_at_the_nominal_budget": rates, "first_tick_caps": caps,
                      "systems": {name: {"weights": system["weights"],
                                         "rules": {d: {k: (rules.render(v) if k != "use" else v)
                                                       for k, v in system["rules"][d].items()} for d in system["rules"]}}
                                  for name, (system, _) in systems.items()},
                      "reuse": reuse_info}
        (out / f"preregistration-s{seed}.json").write_text(json.dumps(registered, indent=1) + "\n")

        tasks = {dom: fresh_tasks(mod, used[dom], n_test, "equal-time", seed, dom) for dom, mod in rsi.DOMAINS.items()}
        solved, seconds = {}, {}
        for name, (system, scorer) in systems.items():
            solved[name], seconds[name] = {}, {}
            for dom in rsi.DOMAINS:
                rows = [timed(system, scorer, dom, task, nominal[dom] / 1e6, caps[name][dom]) for task in tasks[dom]]
                solved[name][dom] = [ok for ok, _, _ in rows]
                missed = [wall for ok, wall, _ in rows if not ok]
                seconds[name][dom] = {"mean": float(np.mean([wall for _, wall, _ in rows])),
                                      "mean_when_unsolved": float(np.mean(missed)) if missed else None,
                                      "unsolved_that_ran_out_of_candidates": sum(
                                          wall < nominal[dom] / 1e6 for ok, wall, _ in rows if not ok),
                                      "largest_cap": float(max(cap for _, _, cap in rows))}
        for scorer in scorers:
            getattr(scorer, "close", lambda: None)()
        solved[TIGHT] = {dom: [bool(experiment.tight(dom, mod.context(task), nominal[dom] / 1e6)) for task in tasks[dom]]
                         for dom, mod in rsi.DOMAINS.items()}

        def pair(a, b):
            flat = [(x, y) for dom in rsi.DOMAINS for x, y in zip(solved[a][dom], solved[b][dom])]
            only_a, only_b = sum(x and not y for x, y in flat), sum(y and not x for x, y in flat)
            return {"solved": [sum(x for x, _ in flat), sum(y for _, y in flat)], "only_first": only_a,
                    "only_second": only_b, "p_two_sided": _two_sided(only_a, only_b)}

        pairs = [("self", "blind-tuned"), ("self", TIGHT), ("frozen-hand", "blind-tuned"), ("frozen-hand", TIGHT),
                 ("self+reuse", "self"),
                 ("model at every step+reuse", "model at every step"), ("model at every step+reuse", "self"),
                 ("model at every step+reuse", "blind-tuned")]
        report["seeds"][str(seed)] = {
            "plan_sha256": digest(registered), "reuse": reuse_info,
            "ticks_per_microsecond_at_the_nominal_budget": rates,
            "solved": {name: {dom: sum(rows) for dom, rows in by.items()} for name, by in solved.items()},
            "seconds_per_task": seconds,
            "paired": {f"{a} vs {b}": pair(a, b) for a, b in pairs if a in solved and b in solved}}
    names = list(next(iter(report["seeds"].values()))["solved"])
    report["total_solved"] = {name: {dom: sum(s["solved"][name][dom] for s in report["seeds"].values())
                                     for dom in rsi.DOMAINS} for name in names}
    report["tests_per_project_and_seed"] = n_test
    (out / "results.json").write_text(json.dumps(report, indent=1) + "\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("experiment", type=Path, help="an experiment folder with preregistration.json and its arms")
    p.add_argument("out", type=Path, help="a new folder for the plan and the results")
    p.add_argument("--tests", type=int, default=100)
    p.add_argument("--calibration", type=int, default=20)
    a = p.parse_args()
    result = evaluate(a.experiment, a.out, a.tests, a.calibration)
    for name, by in result["total_solved"].items():
        print(f"{name:28s} " + "  ".join(f"{dom} {count}" for dom, count in by.items()))
