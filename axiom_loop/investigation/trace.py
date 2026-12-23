"""Where does the beam lose the source program's own intermediate states? No learning, no promotion rights.

The protocol and its decision rule are in docs/source-path.md, fixed before the test tasks were drawn.
"""

import argparse
import random
import subprocess
from concurrent.futures import ProcessPoolExecutor
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory

from ..core import digest
from ..discovery import landmarks as lm
from ..discovery import programs
from ..research import stress
from ..research.cohort import dump, load
from ..synthesis.evolve import expand
from ..synthesis.scale import pins
from .subgoals import targets

SEEDS = (508213, 771904, 136627)
PRACTICE = (990017,)
LENGTH = 25
# arm: (guidance variant, per mille of levels that keep source states, beam width, steps per mode)
ARMS = {
    "plain": (1, 0, 512, 600_000),
    "true_properties": (2, 0, 512, 600_000),
    "keep70": (1, 700, 512, 600_000),
    "keep90": (1, 900, 512, 600_000),
    "keep100": (1, 1000, 512, 600_000),
    "large": (1, 0, 4096, 6_000_000),
}


def payload(t, ops, arm, mode, salt):
    variant, keep, width, budget = ARMS[arm]
    macros = [expand(ops, [i + lm.nnps.END]) for i in range(len(ops))]
    args = [LENGTH, width, budget, mode, len(macros), 0]
    args += ["".join(chr(97 + k) for k in unit) for unit in macros]

    def rows(lists):
        for x in lists:
            args.extend((len(x), *x))

    rows(t["ins"])
    rows(t["outs"])
    guide = targets(t).reshape(5, 4, 5).transpose(1, 0, 2).clip(0, 1).ravel() if variant == 2 else [0.0] * 100
    args.extend([variant, *guide, keep, salt, LENGTH])
    for d in range(1, LENGTH + 1):
        rows(lm.outputs(t["hidden"]["prog"][:d], t["ins"]))
    return " ".join(map(str, args)) + "\n", width, budget


def follow(text, width):
    """What happened to the source states in one search: a summary of the native trace."""
    levels, end = {}, None
    for line in text.splitlines():
        kind, *v = line.split()
        v = [int(k) for k in v]
        if kind == "N":
            continue
        if kind == "B":
            end = v
        else:
            levels.setdefault(v[0], {"G": [], "D": [], "R": []})[kind].append(v[1:])
    top = max(levels, default=0)
    kept = {d: [r for r in levels[d]["R"] if r[1] < width] for d in levels}
    last = max((d for d in kept if kept[d]), default=0)      # the last level whose beam holds a source state
    step = max((r[0] for d in kept for r in kept[d]), default=0)
    d, position = last + 1, min((r[1] for r in kept.get(last, [])), default=0)
    here = levels.get(d, {"G": [], "D": [], "R": []})
    if here["R"]:                                            # scored, and below the cut: the best placed one
        j, rank, total = min(here["R"], key=lambda r: r[1])
        out = {"why": "ranked_out", "rank": rank, "candidates": total, "next": j}
    elif end and end[0] == d and end[1] <= position:
        out = {"why": "budget"}                              # the steps ran out before it was expanded
    elif here["D"]:
        out = {"why": "seen_before"}                         # reached again after an earlier copy was cut
    elif here["G"] or d > top:
        out = {"why": "matched_or_limit"}
    else:
        out = {"why": "no_successor"}
    return {"furthest": step, "level": last, "stopped": end, **out}


def execute(job):
    exe, ops, t, arm, salt = job
    record = {"p": None, "work": [], "modes": []}
    for mode in range(3):
        text, width, budget = payload(t, ops, arm, mode, salt)
        r = subprocess.run([str(exe)], input=text, text=True, capture_output=True, timeout=1200, check=True)
        steps, joins, rejected, cut, *p = map(int, r.stdout.split())
        lm.require(0 <= steps <= budget and 0 <= rejected <= joins and 0 <= cut <= len(p), "wrong native counters")
        record["work"].append(steps)
        record["modes"].append(follow(r.stderr, width))
        if p:
            lm.require(programs.checked(p, [t], LENGTH), "candidate failed independent replay")
            record["p"] = p
            break
    return record


def draw(seeds, n):
    seen, tasks = set(), []
    for seed in seeds:
        rng = random.Random(seed)
        tasks += [stress.shifted("nnps", LENGTH, rng, seen) for _ in range(n)]
    lm.require(len({tuple(t["hidden"]["prog"]) for t in tasks}) == len(tasks), "repeated source")
    return tasks


def judge(tasks, rows):
    """Visible matches, five hidden, and all 69 hidden inputs. Only this function sees hidden rows."""
    dsl, _ = lm.nnps._import()
    for i, (t, row) in enumerate(zip(tasks, rows, strict=True)):
        xs = dsl.sample_inputs(random.Random(448201 + i), n_ex=64)
        lm.require(not any(x in t["ins"] + t["hidden"]["gen_ins"] for x in xs), "overlap")
        want = lm.outputs(t["hidden"]["prog"], xs)
        for rec in row.values():
            p = rec["p"]
            rec["hidden5"] = bool(p) and lm.nnps.truth(t, [*p, lm.nnps.END])
            rec["strict"] = rec["hidden5"] and lm.outputs(p, xs) == want


def paired(rows, a, b):
    """Strict successes of a against b on the same tasks, with the exact two-sided sign test."""
    more = sum(r[a]["strict"] and not r[b]["strict"] for r in rows)
    less = sum(r[b]["strict"] and not r[a]["strict"] for r in rows)
    n = more + less
    tail = sum(comb(n, k) for k in range(max(more, less), n + 1)) / 2**n
    return {"gained": more, "lost": less, "p": min(1.0, 2 * tail)}


def summary(rows):
    out = {}
    for arm in ARMS:
        recs = [r[arm] for r in rows]
        out[arm] = {
            "visible": sum(r["p"] is not None for r in recs),
            "hidden5": sum(r["hidden5"] for r in recs),
            "strict": sum(r["strict"] for r in recs),
            "steps": sum(sum(r["work"]) for r in recs),
        }
    # The loss in plain search: of the up to three modes, the one that followed the source furthest.
    lost = [max(r["plain"]["modes"], key=lambda m: m["furthest"]) for r in rows if not r["plain"]["strict"]]
    why = {}
    for m in lost:
        why[m["why"]] = why.get(m["why"], 0) + 1
    ranked = [m for m in lost if m["why"] == "ranked_out"]
    width = ARMS["plain"][2]
    out["plain_losses"] = {
        "failures": len(lost),
        "why": why,
        "furthest": sorted(m["furthest"] for m in lost),
        "rank_over_width": sorted(round(m["rank"] / width, 2) for m in ranked),
        "rank_share": sorted(round(m["rank"] / m["candidates"], 3) for m in ranked),
    }
    out["against_plain"] = {arm: paired(rows, arm, "plain") for arm in ARMS if arm != "plain"}
    n = len(rows)
    gain = {arm: out[arm]["strict"] - out["plain"]["strict"] for arm in ARMS}
    out["rule"] = {
        "ranked_out_share": why.get("ranked_out", 0) / max(1, len(lost)),
        "perfect_ranking_gain": gain["keep100"] / n,
        "larger_search_gain": gain["large"] / n,
        "build_a_ranker": why.get("ranked_out", 0) >= 0.2 * len(lost)
        and gain["keep100"] >= 0.1 * n
        and out["against_plain"]["keep100"]["p"] <= 0.05
        and gain["large"] <= gain["keep100"] / 2,
    }
    return out


def ranks(path, dest, workers=2):
    """After the run, exploratory: with the source's states kept, where does the ordinary score put each next one?

    Levels where the plain search cut the path are bad by construction. This looks at every level instead."""
    if dest.exists():
        raise ValueError("new destination required")
    data, ops = load(path), load(lm.REPORTS / "operators.json")["ops"]
    tasks = draw(data["seeds"], data["per_seed"])
    lm.require(digest(tasks) == data["tasks"], "tasks changed")
    with TemporaryDirectory() as folder, ProcessPoolExecutor(workers) as pool:
        exe = programs.build(Path(folder) / "trace", trace=True)
        rows = list(pool.map(natural, [(exe, ops, t, i) for i, t in enumerate(tasks)]))
    dump(dest, dict(tasks=data["tasks"], note="first search mode, keep100; [level, source state, rank from 0, candidates]", rows=rows))
    return rows


def natural(job):
    exe, ops, t, salt = job
    text, _, _ = payload(t, ops, "keep100", 0, salt)
    r = subprocess.run([str(exe)], input=text, text=True, capture_output=True, timeout=1200, check=True)
    best = {}
    for line in r.stderr.splitlines():
        if line[0] == "N":                            # the source state furthest along at each level
            d, j, rank, total = map(int, line[2:].split())
            if d not in best or j > best[d][1]:
                best[d] = [d, j, rank, total]
    return [best[d] for d in sorted(best)]


def audit(path):
    """Redraw the tasks, replay every answer, judge it again and recompute the summary. Searches are not repeated."""
    data = load(path)
    tasks = draw(data["seeds"], data["per_seed"])
    lm.require(digest(tasks) == data["tasks"] and digest(data["rows"]) == data["predictions"], "data changed")
    lm.require({k: list(v) for k, v in ARMS.items()} == {k: list(v) for k, v in data["arms"].items()}, "arms changed")
    for t, row in zip(tasks, data["rows"], strict=True):
        for rec in row.values():
            lm.require(rec["p"] is None or programs.checked(rec["p"], [t], LENGTH), "bad proposal")
    rows = [{arm: {k: v for k, v in rec.items() if k not in ("hidden5", "strict")} for arm, rec in row.items()} for row in data["rows"]]
    judge(tasks, rows)
    lm.require(rows == data["rows"] and summary(rows) == data["summary"], "results changed")
    return data["summary"]


def run(dest, seeds=SEEDS, n=50, workers=2):
    if dest.exists() or not (1 <= n <= 1000 and 1 <= workers <= 32):
        raise ValueError("new destination and valid limits required")
    pin = pins("nnps")
    tasks, ops = draw(seeds, n), load(lm.REPORTS / "operators.json")["ops"]
    with TemporaryDirectory() as folder, ProcessPoolExecutor(workers) as pool:
        exe = programs.build(Path(folder) / "trace", trace=True)
        plain = programs.build(Path(folder) / "plain")
        jobs = [(i, arm, (exe, ops, t, arm, i)) for i, t in enumerate(tasks) for arm in ARMS]
        rows = [{} for _ in tasks]
        for (i, arm, _), rec in zip(jobs, pool.map(execute, (j for _, _, j in jobs)), strict=True):
            rows[i][arm] = rec
        # The traced plain arm must be the ordinary solver: same answers, same steps.
        for t, row in zip(tasks, rows, strict=True):
            for mode, steps in enumerate(row["plain"]["work"]):
                p, c = programs.search(plain, [t], ops, LENGTH, ARMS["plain"][3], ARMS["plain"][2], mode)
                last = mode + 1 == len(row["plain"]["work"])
                lm.require(c["steps"] == steps and p == (row["plain"]["p"] if last else None), "tracing changed the search")
    judge(tasks, rows)
    stats = summary(rows)
    pin.check()
    dump(dest, dict(project=pin.commit, seeds=seeds, per_seed=n, arms=ARMS, tasks=digest(tasks), operators=digest(ops),
                    predictions=digest(rows), rows=rows, summary=stats))
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--practice", action="store_true", help="development tasks instead of the test seeds")
    parser.add_argument("-n", type=int, default=50)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--audit", action="store_true", help="check saved results without searching")
    parser.add_argument("--ranks", type=Path, help="exploratory: natural ranks for the tasks of this saved run")
    args = parser.parse_args()
    if args.audit:
        print(audit(args.dest)["rule"])
    elif args.ranks:
        ranks(args.ranks, args.dest, args.workers)
    else:
        print(run(args.dest, PRACTICE if args.practice else SEEDS, args.n, args.workers))
