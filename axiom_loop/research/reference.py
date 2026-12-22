"""Cache frozen baseline outcomes. The trainer never consumes these files."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse

from .cohort import baseline, checked, dump, load, reference
from .. import memory, rsi
from ..core import digest, file_digest


def score(args):
    run, data, dest, seed = args
    system, folder, _, _, records = baseline(run)
    seals = load(data / "seals.json")
    plan = checked(data, "plan.json", seals)
    if records[-1]["hash"] != plan["ledger"] or system != plan["parent"]:
        raise ValueError("different baseline")
    sc = memory.Scorer(folder, rsi.DOMAINS, "frozen")
    result = {"cohort": digest(seals)}
    for part in ("gate", "test"):
        tasks = checked(data, f"{part}-{seed}.json", seals)
        rows = reference(system, sc, tasks, plan["budget"])
        result[part] = {d: [[r.cost, r.answer] for r in results] for d, results in rows.items()}
    sc.close()
    dump(dest / f"reference-{seed}.json", result)
    return seed


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "data", "dest"):
        p.add_argument(name, type=Path)
    p.add_argument("--workers", type=int, default=3)
    args = p.parse_args()
    args.dest.mkdir(parents=True, exist_ok=False)
    count = load(args.data / "plan.json")["seeds"]
    with ProcessPoolExecutor(args.workers) as pool:
        for i in pool.map(score, [(args.run, args.data, args.dest, i) for i in range(count)]):
            print("reference complete", i, flush=True)
    dump(args.dest / "seals.json", {p.name: file_digest(p) for p in args.dest.glob("reference-*.json")})
