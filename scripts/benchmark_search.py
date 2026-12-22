"""Measure search scheduling separately from real judge and training times.

Run from the repository root with python -m scripts.benchmark_search.
The reject-all judge forces a full search. The reference is another checkout
of this repository running the same script and NumPy version.
"""
import argparse
import json
import statistics
import time

from axiom_loop import engine, model, vocab
from axiom_loop.domains import maggrav, nnps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=15)
    args = parser.parse_args()
    for mod, budget in ((nnps, 60_000), (maggrav, 120_000)):
        for priority in (("L",), ("-", "L", "*", "2", "*", "2", "o")):
            samples = []
            for _ in range(args.repeats + 1):
                ctx = engine.TaskCtx(mod.NAME, vocab.prompt_ids(mod.NAME, ""), mod.GRAMMAR,
                                     lambda _: False, mod.VERIFY_TICKS)
                start = time.perf_counter_ns()
                r = engine.search(ctx, model.UniformScorer(), priority, ("1",), budget)
                samples.append((time.perf_counter_ns() - start) / 1e6)
            print(json.dumps({"domain": mod.NAME, "priority": priority, "budget": budget,
                              "pops": r.pops, "checks": r.verifies, "expansions": r.expands,
                              "median_ms": statistics.median(samples[1:])}))


if __name__ == "__main__":
    main()
