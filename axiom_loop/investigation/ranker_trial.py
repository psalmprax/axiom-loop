"""The registered test of the trained rankers (docs/training.md). Tasks and the 69 hidden checks come from trace.py."""

import argparse
import hashlib
import json
import random
import time
from pathlib import Path

import torch

from ..discovery import programs
from . import ranker as rk
from . import trace

TEST, PRACTICE = (604171, 318829, 920443), (990017,)
WIDTH, LARGE = 2800, 14000


def letters(p):
    return "".join(chr(97 + k) for k in p) if p else ""


def right(tasks, answers):
    """Strict verdict of one answer per task, by the project's own judge."""
    rows = [{"a": {"p": list(p) if p else None}} for p in answers]
    for t, r in zip(tasks, rows, strict=True):
        if r["a"]["p"] and not programs.checked(r["a"]["p"], [t], rk.LEN):
            raise ValueError("an answer does not fit its examples")
    trace.judge(tasks, rows)
    return [int(r["a"]["strict"]) for r in rows]


def compare(a, b, flips=100_000):
    """Mean difference per task and a two-sided sign-flip test over tasks. a, b: per-task means over training seeds."""
    d = [x - y for x, y in zip(a, b, strict=True)]
    real = sorted(v for v in d if v)
    rng, seen = random.Random(7), abs(sum(real)) - 1e-9
    hits = sum(abs(sum(v if rng.random() < 0.5 else -v for v in real)) >= seen for _ in range(flips))
    return {"gain": sum(d), "of": len(d), "p": (hits + 1) / (flips + 1)}


def summary(arms, seeds, n):
    def mean(stage, field="first"):
        rows = [arms[f"{stage}-{s}"][field] for s in seeds]
        return [sum(v) / len(v) for v in zip(*rows)]

    out = {name: {"first": sum(a["first"]), "chosen": sum(a["chosen"]), "fits": a["fits"], "held": round(sum(a["held"]) / n, 2),
                  "seconds": a["seconds"]} for name, a in arms.items()}
    trained = compare(mean("post"), arms["untrained_large"]["first"])
    reward = compare(mean("rl"), mean("post"))
    low, high = sorted((trained, reward), key=lambda r: r["p"])
    low["holm"], high["holm"] = min(1, 2 * low["p"]), max(min(1, 2 * low["p"]), high["p"])
    better = sum(sum(arms[f"rl-{s}"]["first"]) > sum(arms[f"post-{s}"]["first"]) for s in seeds)
    return {"arms": out, "training": trained, "reward": reward, "seeds_where_rl_is_ahead": better,
            "keep_training": trained["gain"] >= 0.02 * n and trained["holm"] <= 0.05,
            "keep_rl": reward["gain"] >= 0.01 * n and reward["holm"] <= 0.05 and better >= 2,
            "exploratory": {"chooser_on_post": compare(mean("post", "chosen"), mean("post")),
                            "post_against_pre": compare(mean("post"), mean("pre")),
                            "same_steps": compare(mean("post"), arms["untrained"]["first"])}}


def run(folder, seeds, n, practice=False, say=print):
    device = rk.pick_device()
    dest = folder / ("practice.json" if practice else "trial.json")
    if dest.exists():
        raise ValueError("this trial has been run")
    tasks, ends = trace.draw(PRACTICE if practice else TEST, n), rk.Endings(device)
    chooser = rk.Chooser().to(device)
    chooser.load_state_dict(torch.load(folder / "chooser.pt", map_location=device, weights_only=True))
    chooser.eval()
    plan = [("untrained", "hand2", None, WIDTH, False), ("untrained_large", "hand2", None, LARGE, False)]
    plan += [(f"{s}-{k}", "model", f"{s}-{k}", WIDTH, False) for k in seeds for s in ("pre", "post", "rl")]
    plan += [("ceiling", "model", f"post-{seeds[0]}", WIDTH, True)]
    saved, mark = folder / (dest.stem + ".partial.json"), [trace.digest(tasks), WIDTH, LARGE]
    before = json.loads(saved.read_text()) if saved.exists() else {"mark": mark, "arms": {}}
    if before["mark"] != mark:
        raise ValueError("the saved part belongs to another test")
    arms = before["arms"]                              # finished arms are kept, never searched twice
    for name, kind, weights, width, keep in plan:
        if name in arms:
            continue
        net = None
        if weights:
            state = torch.load(folder / f"{weights}.pt", map_location=device, weights_only=True)
            net = rk.Ranker(state["a.weight"].shape[0]).to(device)
            net.load_state_dict(state)
        rows, seconds = rk.solve(tasks, kind, net, width, device, ends, at_once=1 if width > WIDTH else 4, keep=keep)
        picks = rk.choose(chooser, tasks, rows, device)
        first = [r["answers"][0] if r["answers"] else None for r in rows]
        chosen = [r["answers"][i] if i is not None else None for r, i in zip(rows, picks)]
        arms[name] = {"first": right(tasks, first), "chosen": right(tasks, chosen), "fits": sum(p is not None for p in first),
                      "held": [r["held"] for r in rows], "seconds": round(seconds, 1),
                      "answers": [letters(p) for p in first], "chosen_answers": [letters(p) for p in chosen]}
        a = arms[name]
        say(f"{time.strftime('%H:%M')} {name:16s} fits {a['fits']:4d} fully right {sum(a['first']):4d} with the chooser {sum(a['chosen']):4d} "
            f"held {sum(a['held']) / len(tasks):5.2f}  {seconds / len(tasks):.2f}s a task", flush=True)
        rk.put(saved, lambda f: f.write_text(json.dumps(before)))
    result = {"practice": practice, "seeds": list(PRACTICE if practice else TEST), "per_seed": n, "training_seeds": list(seeds), "tasks": trace.digest(tasks),
              "device": torch.cuda.get_device_name() if device.type == "cuda" else "cpu", "arms": arms, "summary": summary(arms, seeds, len(tasks))}
    rk.put(dest, lambda f: f.write_text(json.dumps(result)))
    return result


def audit(path):
    """Redraw the tasks, judge every stored answer again and recompute the summary. Searches are not repeated."""
    data = json.loads(Path(path).read_text())
    tasks = trace.draw(data["seeds"], data["per_seed"])
    if trace.digest(tasks) != data["tasks"]:
        raise ValueError("tasks changed")
    for a in data["arms"].values():
        for field, words in (("first", "answers"), ("chosen", "chosen_answers")):
            if right(tasks, [[ord(c) - 97 for c in w] or None for w in a[words]]) != a[field]:
                raise ValueError("verdicts changed")
    if summary(data["arms"], data["training_seeds"], len(tasks)) != data["summary"]:
        raise ValueError("summary changed")
    return data["summary"]


def bits(result):
    """A short form that can be read off a screen: one hexadecimal string of verdicts per arm, and a digest of the full file."""
    lines = [f"{name} {int('1' + ''.join(map(str, a['first'])), 2):x} {int('1' + ''.join(map(str, a['chosen'])), 2):x}" for name, a in result["arms"].items()]
    return "\n".join([*lines, "sha256 " + hashlib.sha256(json.dumps(result).encode()).hexdigest()])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3], help="training seeds")
    parser.add_argument("-n", type=int, default=200, help="tasks for each task seed")
    parser.add_argument("--practice", action="store_true")
    parser.add_argument("--audit", action="store_true", help="folder is a saved trial.json")
    args = parser.parse_args()
    if args.audit:
        print(json.dumps(audit(args.folder), indent=1))
    else:
        found = run(args.folder, args.seeds, args.n, args.practice)
        print(json.dumps(found["summary"], indent=1))
        print(bits(found))
