"""Controls for the large trial: what the ranked list, the search and the scoring each contribute.

search     the first shards solved again three ways: ranked list and search (must reproduce
           the archive), ranked list alone, native search alone with an empty list
strict     every archived program answer rechecked on its visible and hidden examples and
           re-scored against the hidden program on a fixed panel of 200 inputs
coverage   whether the hidden function of each task was already in the ranked list, by exact
           tokens or as another spelling with the same outputs on the panel
campaign   the two campaign monitors split by whether the hidden function was in the teaching data
equations  the size of the complete equation table and the number of distinct answers

Nothing here changes a published file or steers a solver. Tasks are regenerated from the
archived shard seeds with the pinned project code. Hidden programs are read only to score
answers that are already fixed.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import time

from ..core import digest, file_digest
from ..domains import nnps
from ..research.cohort import dump, load
from ..synthesis import branch, scale, short
from ..synthesis.audit import check
from . import campaign as rounds, replay

PANEL = 200
PANEL_SEED = 20261219
GROUPS = ("sequence", "function", "unseen")
MODES = (("list and search", True, True), ("list only", True, False), ("search only", False, True))


def panel(wide=False, size=PANEL, seed=PANEL_SEED):
    """Fixed scoring inputs. The default follows the task generator (six to nine values per
    list). The wide panel also holds shorter lists, a stricter reading of 'the same function'."""
    dsl, _ = nnps._import()
    rng = random.Random(seed + int(wide))
    if not wide:
        return dsl.sample_inputs(rng, n_ex=size)
    return [[rng.randint(-9, 9) for _ in range(rng.randint(1, 9))] for _ in range(size)]


class Scorer:
    """Outputs on one fixed panel, cached per program and per pair of programs."""

    def __init__(self, inputs):
        self.run = nnps._import()[0].run
        self.inputs = inputs
        self.pairs, self.classes, self.known, self.tokens = {}, {}, set(), set()

    def behaviour(self, program):
        key = tuple(program)
        if key not in self.classes:
            outputs = [self.run(list(key), x) for x in self.inputs]
            self.classes[key] = hashlib.sha256(repr(outputs).encode()).digest()
        return self.classes[key]

    def agree(self, source, answer):
        a, b = tuple(source), tuple(answer)
        if a == b:
            return True
        if (a, b) not in self.pairs:
            self.pairs[a, b] = all(self.run(list(a), x) == self.run(list(b), x) for x in self.inputs)
        return self.pairs[a, b]

    def learn(self, programs):
        """Register the programs a solver was given, to classify later hidden programs."""
        for p in programs:
            self.tokens.add(tuple(p))
            self.known.add(self.behaviour(p))
        return self

    def group(self, source):
        if tuple(source) in self.tokens:
            return "sequence"
        return "function" if self.behaviour(source) in self.known else "unseen"


def opened(root):
    plan = load(root / "nnps/plan.json")
    check(plan["domain"] == "nnps" and plan["source"] == scale.files("nnps"), "solver changed")
    check(file_digest(root / "compact.json") == plan["model"], "wrong ranked list")
    pin = scale.pins("nnps")
    check(pin.commit == plan["judge"], "project changed")
    return plan, pin


def cohort(folder, plan, i):
    """Regenerate one archived shard and pair every task with its recorded row."""
    receipt = load(folder / f"{i}.json")
    path = folder / f"{i}.jsonl.gz"
    check(receipt["index"] == i and receipt["plan"] == digest(plan)
          and file_digest(path) == receipt["sha256"], "shard changed")
    check(receipt["seed"] == int(digest(["nnps", plan["seed"], i])[:16], 16), "wrong seed")
    tasks = nnps.make_tasks(receipt["seed"], receipt["n"])
    with gzip.open(path, "rt") as stream:
        rows = [json.loads(line) for line in stream]
    check(len(rows) == len(tasks) and all(r[0] == nnps.key(t) for r, t in zip(rows, tasks)),
          "task regeneration failed")
    return tasks, rows


_STATE = {}


def _scorer(root, ranked=True):
    """One panel per worker process, with the ranked list registered when groups are needed."""
    if (root, ranked) not in _STATE:
        programs = load(root / "compact.json")["programs"] if ranked else []
        _STATE[root, ranked] = Scorer(panel()).learn(programs)
    return _STATE[root, ranked]


def _score(args):
    root, i = args
    plan = load(root / "nnps/plan.json")
    tasks, rows = cohort(root / "nnps", plan, i)
    scorer = _scorer(root)
    stats = Counter()
    for task, (_, answer, good, _) in zip(tasks, rows):
        source = task["hidden"]["prog"]
        check(type(good) is bool and good == bool(answer and nnps.truth(task, answer)),
              "hidden verdict changed")
        same = False
        if answer is not None:
            check(answer[-1] == nnps.END and nnps.verify(task, answer[:-1]),
                  "recorded answer fails its examples")
            same = scorer.agree(source, answer[:-1])
        group = scorer.group(source)
        stats["n"] += 1
        stats["hidden"] += good
        stats["strict"] += good and same
        stats["panel only"] += same and not good
        stats[group, "n"] += 1
        stats[group, "hidden"] += good
        stats[group, "strict"] += good and same
    return i, {"|".join(k) if type(k) is tuple else k: v for k, v in stats.items()}


def strict(root, shards, workers):
    totals = Counter()
    per_shard = [None] * shards
    with ProcessPoolExecutor(workers) as pool:
        for i, stats in pool.map(_score, ((root, i) for i in range(shards))):
            totals.update(stats)
            per_shard[i] = stats["strict"]
            print("strict", i, stats["hidden"], stats["strict"], flush=True)
    groups = {g: {k: totals[f"{g}|{k}"] for k in ("n", "hidden", "strict")} for g in GROUPS}
    check(sum(v["n"] for v in groups.values()) == totals["n"], "groups do not partition the tasks")
    scores = {k: totals[k] for k in ("n", "hidden", "strict")}
    scores.update(shards=shards, agree_on_panel_but_fail_hidden=totals["panel only"], per_shard=per_shard)
    return scores, dict(groups, shards=shards)


def _search(args):
    root, i, binary = args
    plan = load(root / "nnps/plan.json")
    tasks, rows = cohort(root / "nnps", plan, i)
    programs = load(root / "compact.json")["programs"]
    scorer = _scorer(root, ranked=False)
    out, archived = {}, [r[2] for r in rows]
    for name, ranked, fallback in MODES:
        start = time.perf_counter()
        answers = list(short.predict(binary, programs if ranked else [], tasks, fallback))
        stats = Counter(n=len(tasks), seconds=time.perf_counter() - start)
        if ranked and fallback:
            check(all([list(a) if a else None, steps] == [r[1], r[3]]
                      for (a, steps, _), r in zip(answers, rows)), "archive not reproduced")
        for task, (a, steps, _), before in zip(tasks, answers, archived):
            five = bool(a and nnps.truth(task, a))
            stats["answered"] += a is not None
            stats["hidden"] += five
            stats["strict"] += bool(five and scorer.agree(task["hidden"]["prog"], a[:-1]))
            stats["steps"] += steps
            stats["wins"] += five and not before
            stats["losses"] += before and not five
        out[name] = dict(stats)
    return i, out


def search(root, shards, workers):
    totals = {name: Counter() for name, _, _ in MODES}
    with TemporaryDirectory() as work:
        binary = short.build(Path(work) / "batch")
        with ProcessPoolExecutor(workers) as pool:
            for i, out in pool.map(_search, ((root, i, binary) for i in range(shards))):
                for name, stats in out.items():
                    totals[name].update(stats)
                print("search", i, {k: v["hidden"] for k, v in out.items()}, flush=True)
    check(totals["list and search"]["wins"] == totals["list and search"]["losses"] == 0,
          "archived verdicts not reproduced")
    return dict(shards=shards, modes={k: dict(v) for k, v in totals.items()},
                note="wins and losses are hidden verdicts against the archived run on the same tasks; "
                     "seconds are wall-clock on a shared host")


def _monitor(tree, tasks, audit_seed, scorers):
    dsl, _ = nnps._import()
    rng = random.Random(audit_seed)
    out = {name: {g: Counter() for g in GROUPS} for name in scorers}
    for task, source in tasks:
        checks = dsl.sample_inputs(rng)
        answer = next((p for p in branch.route(tree, task["feat"]) if nnps.verify(task, p)), None)
        five = answer is not None and all(dsl.run(source, x) == dsl.run(answer, x) for x in checks)
        for name, scorer in scorers.items():
            stats = out[name][scorer.group(source)]
            stats["n"] += 1
            stats["solved"] += answer is not None
            stats["correct"] += five
            stats["strict"] += bool(five and scorer.agree(source, answer))
    return {name: {g: {k: v[k] for k in ("n", "solved", "correct", "strict")} for g, v in groups.items()}
            for name, groups in out.items()}


def campaign(folder):
    """Split both monitors by whether the hidden function was in the teaching data."""
    model = replay.validate_library(folder)
    result = load(folder / "result.json")
    config = result["config"]
    pin = scale.pins("nnps")
    check(config["project"] == pin.commit, "project changed")
    seed, monitor = config["seed"], config["monitor"]
    used, taught = set(), []
    start = rounds.draw(seed, 1000, used, split=True)
    taught.extend(p for _, p in start)
    for i in range(1, result["rounds"] + 1):
        state = load(rounds.pointer(folder, i))
        used.update(state["keys"])
        taught.extend(p for _, p in state["new"])
    cohorts = {"general": (rounds.draw(seed + 201, monitor, used, split=True), seed + 301),
               "held_program": (rounds.draw(seed + 202, monitor, used, split=True, reserve=True), seed + 302)}
    check(digest(sorted(used)) == result["task_keys"], "campaign tasks changed")
    check(len({tuple(p) for p in taught}) == result["source_programs"], "teaching set changed")
    scorers = {"generator": Scorer(panel()).learn(taught), "wide": Scorer(panel(True)).learn(taught)}
    first = rounds.library([(t["feat"], p) for t, p in start], "frequency", [])[0]
    out = {"teaching": {"programs": len(scorers["generator"].tokens),
                        "functions": {k: len(s.known) for k, s in scorers.items()}}, "rounds": {}}
    for step, tree in ((0, first), (result["rounds"], model["tree"])):
        row = {}
        published = next(c for c in result["curve"] if c["round"] == step)
        for name, (tasks, audit_seed) in cohorts.items():
            row[name] = _monitor(tree, tasks, audit_seed, scorers)
            for panels in row[name].values():
                for k in ("solved", "correct"):
                    check(sum(g[k] for g in panels.values()) == published[name][k],
                          "published campaign result not reproduced")
        out["rounds"][str(step)] = row
    pin.check()
    return out


def equations(root=None):
    table = scale.equations()
    out = dict(expressions=sum(map(len, table.values())), signatures=len(table))
    if root is not None and (root / "mag/summary.json").exists():
        summary = load(root / "mag/summary.json")
        answers, n, correct = set(), 0, 0
        for receipt in summary["receipts"]:
            path = root / f"mag/{receipt['index']}.jsonl.gz"
            check(file_digest(path) == receipt["sha256"], "shard changed")
            with gzip.open(path, "rt") as stream:
                for line in stream:
                    _, answer, good, _ = json.loads(line)
                    n += 1
                    correct += good
                    if good:
                        answers.add(tuple(answer))
        check(n == summary["totals"]["n"] and correct == summary["totals"]["correct"], "bad equation totals")
        out.update(tasks=n, correct=correct, distinct_correct_answers=len(answers))
    return out


def ranked_list(root):
    """Size of the ranked list and the length up to which it holds every possible program."""
    by_length = Counter(len(p) for p in {tuple(p) for p in load(root / "compact.json")["programs"]})
    complete = 0
    while by_length[complete + 1] == nnps.END ** (complete + 1):
        complete += 1
    return dict(programs=sum(by_length.values()), by_length={str(k): by_length[k] for k in sorted(by_length)},
                complete_up_to=complete)


def run(root, dest, shards=10, strict_shards=None, workers=2, campaign_folder=None):
    if dest.exists() or min(shards, workers) < 1:
        raise ValueError("use a new output path and positive counts")
    plan, pin = opened(root)
    total = plan["shards"] if strict_shards is None else strict_shards
    check(shards <= plan["shards"] and 1 <= total <= plan["shards"], "more shards than the trial has")
    inputs = panel()
    report = dict(plan=digest(plan), model=plan["model"], judge=plan["judge"],
                  source=file_digest(Path(__file__)),
                  panel=dict(size=len(inputs), seed=PANEL_SEED, digest=digest(inputs),
                             wide_digest=digest(panel(True))))
    report["list"] = ranked_list(root)
    report["search"] = search(root, shards, workers)
    report["strict"], report["coverage"] = strict(root, total, workers)
    folder = campaign_folder or root / "campaign"
    if folder.exists():
        report["campaign"] = campaign(folder)
    report["equations"] = equations(root)
    pin.check()
    check(plan["source"] == scale.files("nnps") and file_digest(root / "compact.json") == plan["model"],
          "source changed")
    dump(dest, report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--shards", type=int, default=10, help="first shards to solve again three ways")
    p.add_argument("--strict-shards", type=int, help="shards to re-score, default all")
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--campaign-folder", type=Path)
    result = run(**vars(p.parse_args()))
    print(json.dumps({k: result[k] for k in ("search", "equations")}))
