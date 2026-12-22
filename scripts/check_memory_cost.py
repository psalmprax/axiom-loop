"""Measure setup and continuation cost of a trained memory snapshot on this host."""
import argparse
from pathlib import Path
import statistics
import time

from axiom_loop import memory, rsi, vocab


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    scorer = memory.Scorer(args.snapshot, rsi.DOMAINS, "profile")
    for d, mod in rsi.DOMAINS.items():
        n = len(scorer.index[d][1])
        times = []
        calls = []
        for t in mod.make_tasks(6981, 50):
            prompt = vocab.prompt_ids(d, mod.prompt_text(t))
            start = time.perf_counter_ns()
            guide = scorer.prepare(prompt, mod.GRAMMAR)
            times.append((time.perf_counter_ns() - start) / 1000)
            start = time.perf_counter_ns()
            for _ in range(100):
                guide.distribution(())
            calls.append((time.perf_counter_ns() - start) / 100_000)
        print(d, n, "rows, median setup us", round(statistics.median(times), 2),
              "charged", scorer.setup_ticks(d), "median root us", round(statistics.median(calls), 2),
              "charged", memory.CALL)


if __name__ == "__main__":
    main()
