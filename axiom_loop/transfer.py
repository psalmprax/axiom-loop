"""Does what the model learns on one project help it on the other?

    python -m axiom_loop.transfer OUT [--examples 3000] [--steps 1500] [--seed 0]

Four models start from the same weights. One is left untrained; one practises on program
tasks only, one on mag-grav tasks only, one on both. Practice tasks are the loop's own:
answers sampled from the grammar, turned into tasks by the project's executor and accepted
by the project's judge. All four then search fresh tasks under the default rules, which
consult the model at every step, with the loop's budgets and prices.

Each comparison is one of the loop's certificates: an anytime-valid test that the candidate's
mean compute cost per fresh task is lower than the baseline's, in batches of 20 tasks, with
all tests of the run sharing one 5% error budget. The plan is written before any test task
is drawn.

    transfer    trained on the other project only, against a guide that knows nothing
    control     trained on this project only, against the same guide

The baseline is a uniform guide charged like a model: every allowed token equally likely.
An untrained model is not a fair baseline. Its random preferences mislead the search, so
anything that flattens them looks like learning; the first run of this experiment
(runs/transfer-s0) used it and `uniform_control` shows what that did. A certified control
shows that the test can see learning when it is there. The reusing scorer is used for speed;
it gives the plain scorer's numbers.
"""
import argparse
import json
import random
from pathlib import Path

import numpy as np

from . import cert, dreams, engine, model as M, rsi, vocab
from .core import digest
from .equal_time import fresh_tasks
from .representation.reuse import ReusingScorer

QUESTION = "Does practising on one project lower the model's search cost on the other project?"
BATCH, MAX_BATCHES = 20, 12
UNIFORM = "uniform guide"
TESTS = (("transfer to mag-grav", "mag", "programs only", UNIFORM),
         ("transfer to programs", "nnps", "mag-grav only", UNIFORM),
         ("control on programs", "nnps", "programs only", UNIFORM),
         ("control on mag-grav", "mag", "mag-grav only", UNIFORM),
         ("both against own project, programs", "nnps", "both", "programs only"),
         ("both against own project, mag-grav", "mag", "both", "mag-grav only"),
         ("untrained against knowing nothing, programs", "nnps", "untrained", UNIFORM),
         ("untrained against knowing nothing, mag-grav", "mag", "untrained", UNIFORM))


class UniformGuide:
    """Knows nothing and costs what a model costs: every allowed token is equally likely."""
    name, is_model, uid = "model", True, UNIFORM

    def __init__(self, factor: float):
        self.factor = factor

    def dist(self, ids, allowed):
        return np.full(len(allowed), 1.0 / len(allowed))

    def close(self) -> None:
        pass


def practice(seed: int, examples: int, used: dict) -> dict:
    out = {}
    for dom, mod in rsi.DOMAINS.items():
        rng = random.Random(int(digest(["transfer-practice", seed, dom])[:8], 16))
        out[dom] = dreams.make(mod, dreams.Prior(mod.GRAMMAR), examples, 0.3, rng, used[dom])
    return out


def run(out: Path, examples: int = 3000, steps: int = 1500, seed: int = 0, scale: str = "small",
        batch_size: int = BATCH, max_batches: int = MAX_BATCHES) -> dict:
    if min(examples, steps, batch_size, max_batches) <= 0:
        raise ValueError("need positive numbers of examples, steps, tasks and batches")
    out.mkdir(parents=True, exist_ok=False)
    used = {dom: set() for dom in rsi.DOMAINS}
    rows = practice(seed, examples, used)
    sequences = {dom: [vocab.sequence(dom, e["prompt"], e["answer"]) for e in rows[dom]] for dom in rsi.DOMAINS}
    recipes = {"untrained": [], "programs only": sequences["nnps"], "mag-grav only": sequences["mag"],
               "both": sequences["nnps"] + sequences["mag"]}
    models, losses = {}, {}
    for name, data in recipes.items():
        models[name], loss = M.train(M.build(seed), data, steps=steps, seed=seed, threads=1)
        losses[name] = loss if loss == loss else None    # no data, no loss: not a number is not JSON
        M.save(models[name], out / "models" / name.replace(" ", "-"))
    default = rsi.default_rules()
    budget = rsi.SCALES[scale]["budget"]
    plan = {"question": QUESTION, "seed": seed, "practice_examples": {d: len(v) for d, v in rows.items()},
            "training_steps": steps, "final_training_loss": losses, "rules": default, "budget": budget,
            "tests": [dict(name=n, project=d, candidate=c, baseline=b) for n, d, c, b in TESTS],
            "primary": "the first two tests; the next two are controls that must be certified for a null to mean anything",
            "certificate": "cert.Test: anytime-valid mean-cost test on paired fresh tasks, unsolved = the whole budget",
            "alpha": 0.05, "batch": batch_size, "max_batches": max_batches}
    (out / "preregistration.json").write_text(json.dumps(plan, indent=1, default=str, allow_nan=False) + "\n")

    scorers = {name: ReusingScorer(model, uid=name) for name, model in models.items()}
    scorers[UNIFORM] = UniformGuide(M.cost_factor(models["untrained"].config))
    spender = cert.AlphaSpender(0.05)
    report = {"plan_sha256": digest(plan), "question": QUESTION, "tests": []}
    try:
        for name, dom, candidate, baseline in TESTS:
            mod = rsi.DOMAINS[dom]
            priority, consult = default[dom]["priority"], default[dom]["consult"]
            k, alpha = spender.next()
            test = cert.Test(name, candidate, baseline, k, alpha)
            solved = {candidate: 0, baseline: 0}
            for batch in range(max_batches):
                tasks = fresh_tasks(mod, used[dom], batch_size, "transfer-test", seed, name, batch)
                costs = {}
                for system in (candidate, baseline):
                    results = [engine.search(mod.context(task), scorers[system], priority, consult, budget[dom])
                               for task in tasks]
                    costs[system] = [r.cost for r in results]
                    solved[system] += sum(r.solved for r in results)
                test.add(dom, costs[candidate], costs[baseline], budget[dom] + 1)
                if test.decide(last=batch == max_batches - 1) != "open":
                    break
            record = test.record()
            record.update(project=dom, tasks=test.pooled.n, solved=solved)
            report["tests"].append(record)
    finally:
        for scorer in scorers.values():
            scorer.close()
    report["reuse_exact"] = all(s.reuse for s in scorers.values() if isinstance(s, ReusingScorer))
    (out / "results.json").write_text(json.dumps(report, indent=1, default=str, allow_nan=False) + "\n")
    return report


def uniform_control(folder: Path) -> dict:
    """For a finished run: what the uniform guide solves on the very tasks each of its tests used.

    Written for the first run, whose plan compared against the untrained model. This is an
    addition after the fact and says so; it changes nothing in the run's own files."""
    plan = json.loads((folder / "preregistration.json").read_text())
    results = json.loads((folder / "results.json").read_text())
    seed, default, budget = plan["seed"], plan["rules"], plan["budget"]
    used = {dom: set() for dom in rsi.DOMAINS}
    made = practice(seed, max(plan["practice_examples"].values()), used)
    if {d: len(v) for d, v in made.items()} != plan["practice_examples"]:
        raise ValueError("the practice tasks of this run cannot be made again")
    guide = UniformGuide(M.cost_factor(M.build(seed).config))
    out = {"note": "added after the run; not part of its registered plan", "plan_sha256": results["plan_sha256"],
           "tests": []}
    for registered, recorded in zip(plan["tests"], results["tests"]):
        dom, mod = registered["project"], rsi.DOMAINS[registered["project"]]
        solved = 0
        for batch in range(recorded["pairs"] // plan["batch"]):
            for task in fresh_tasks(mod, used[dom], plan["batch"], "transfer-test", seed, registered["name"], batch):
                solved += engine.search(mod.context(task), guide, default[dom]["priority"], default[dom]["consult"],
                                        budget[dom]).solved
        out["tests"].append(dict(test=registered["name"], tasks=recorded["pairs"], solved_by_the_uniform_guide=solved,
                                 solved_as_recorded=recorded["solved"]))
    (folder / "uniform_control.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", type=Path, help="a new folder for the plan, the models and the results")
    p.add_argument("--examples", type=int, default=3000)
    p.add_argument("--steps", type=int, default=1500)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--uniform-control", action="store_true",
                   help="for a finished run in OUT: add what the uniform guide solves on its test tasks")
    a = p.parse_args()
    if a.uniform_control:
        for row in uniform_control(a.out)["tests"]:
            print(f"{row['test']:44s} uniform guide {row['solved_by_the_uniform_guide']:3d} of {row['tasks']:3d}  "
                  f"recorded {row['solved_as_recorded']}")
    else:
        for row in run(a.out, a.examples, a.steps, a.seed)["tests"]:
            print(f"{row['test']:44s} {row['status']:10s} pairs {row['pairs']:4d}  saved {row['saved']:8.2f}  "
                  f"solved {row['solved']}")
