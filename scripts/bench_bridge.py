"""Generate matched candidate pools. Labels are confined to the independent judge."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
from pathlib import Path
import json
import sys
import dsl
from bench_feedback import tasks
from axiom_loop.investigation.bridge import engine, propose


def batch(args):
    exe, depth, width, rowset, control = args
    xs_ys = [(xs, [dsl.run(p, list(x)) for x in xs]) for xs, p, _ in rowset]
    results = []
    for enabled in ([False, True] if control else [True]):
        t = perf_counter()
        pool = propose(exe, xs_ys, width=width, depth=depth, budget=width*24*depth+24000,
                       bridge=enabled)
        elapsed = perf_counter()-t
        for record, (xs, p, hidden), (_, ys) in zip(pool, rowset, xs_ys, strict=True):
            labels = [dsl.run(p, list(x)) for x in hidden]
            fractions = []
            for candidate in record['fits']:
                if any(dsl.run(candidate, list(x)) != y for x, y in zip(xs, ys)):
                    raise ArithmeticError('visible disagreement')
                fractions.append(sum(dsl.run(candidate, list(x)) == y for x, y in zip(hidden, labels)))
            record['matches'] = fractions
        results.append(dict(enabled=enabled, seconds=elapsed, pool=pool))
    return dict(depth=depth, width=width, trials=results)


def generate(dest):
    with engine() as exe, ProcessPoolExecutor(5) as pool:
        jobs = []
        for training, seed, lengths, n, width in (
                (True, 296121, (4, 6, 9, 15, 25), 96, 96),
                (False, 7123878, (5, 25), 160, 384)):
            for length in lengths:
                cases = list(tasks(seed+length, [length]*n, 24 if training else 69,
                                   holdout=not training))
                jobs.extend((exe, length, width, cases[i:i+8], not training)
                            for i in range(0, n, 8))
        data = list(pool.map(batch, jobs))
    Path(dest).write_text(json.dumps(data, separators=(',', ':'), allow_nan=False))


if __name__ == '__main__':
    generate(sys.argv[1])
