"""Time one model call of the prompt-reusing scorer: its fixed part and its cost per new token.

    python -m scripts.call_cost

For the starting model and for a larger one, this times a call on a fresh prompt of several
lengths, a call that extends the previous prompt by one token, and a call that goes back one
token and runs three new ones. A straight line through those times gives microseconds per
call and per new token. The second model shows how well `model.cost_factor` predicts the
cost of a larger model: the prices multiply a call by that factor.
"""
import random
import statistics
import time

import numpy as np

from axiom_loop import model as M
from axiom_loop.domains import nnps
from axiom_loop.representation.reuse import ReusingScorer

LENGTHS = (8, 16, 24, 32, 40)


def measure(net, label, repeats=60, seed=0):
    rng = random.Random(seed)
    scorer = ReusingScorer(net, uid=label)
    ids, size = nnps.GRAMMAR.ids, net.config.vocab_size
    rows = []
    try:
        for n in LENGTHS:
            fresh, one, three = [], [], []
            for _ in range(repeats):
                prompt = [rng.randrange(4, size) for _ in range(n)]
                scorer.cache.clear()
                scorer.forget()
                start = time.perf_counter()
                scorer.dist(prompt, ids)
                fresh.append(time.perf_counter() - start)
                longer = prompt + [rng.randrange(4, size)]
                start = time.perf_counter()
                scorer.dist(longer, ids)
                one.append(time.perf_counter() - start)
                branch = prompt + [rng.randrange(4, size) for _ in range(3)]        # back one token, three new ones
                start = time.perf_counter()
                scorer.dist(branch, ids)
                three.append(time.perf_counter() - start)
            rows.append(dict(length=n, **{name: 1e6 * statistics.median(times)
                                          for name, times in (("fresh", fresh), ("one_more", one), ("three_new", three))}))
        design = np.array([[1, r["length"]] for r in rows] + [[1, 1]] * len(rows) + [[1, 3]] * len(rows), float)
        seconds = np.array([r["fresh"] for r in rows] + [r["one_more"] for r in rows] + [r["three_new"] for r in rows])
        (call, token), *_ = np.linalg.lstsq(design, seconds, rcond=None)
        return dict(model=label, factor=scorer.factor, rewind=scorer.rewind, rows=rows,
                    microseconds_per_call=float(call), microseconds_per_new_token=float(token))
    finally:
        scorer.close()


def main():
    reports = [measure(M.build(0), "starting model"),
               measure(M.build(0, num_hidden_layers=6, intermediate_size=768), "six layers, wider middle")]
    for report in reports:
        print(f"{report['model']}: size factor {report['factor']:.2f}, rewind {report['rewind']}")
        for row in report["rows"]:
            print(f"  {row['length']:2d} tokens fresh {row['fresh']:7.0f} us   one more {row['one_more']:5.0f} us   "
                  f"back one, three new {row['three_new']:5.0f} us")
        print(f"  per call {report['microseconds_per_call']:.0f} us, per new token {report['microseconds_per_new_token']:.0f} us")
    base, large = reports
    print(f"measured cost of the larger model: {large['microseconds_per_call'] / base['microseconds_per_call']:.1f} times "
          f"per call, {large['microseconds_per_new_token'] / base['microseconds_per_new_token']:.1f} times per new token; "
          f"its size factor is {large['factor'] / base['factor']:.1f}")


if __name__ == "__main__":
    main()
