"""Paired, exploratory solver ablations. The 25-instruction source family includes rotation."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import json
from bench_feedback import tasks, dsl, solve


def run(case):
    (xs, p, judge), mode = case
    def oracle(q):
        if q in judge:
            raise ValueError('query in judge')
        return dsl.run(p, list(q))
    ys = list(map(oracle, xs))
    t = perf_counter()
    r = solve(xs, ys, width=32, depth=len(p), observe=oracle, backward=4 if mode else 0,
              affine=mode == 2, seed=201077, diverse=True)
    elapsed = perf_counter()-t
    def strict(a):
        if not a:
            return False
        if not all(dsl.run(a, list(x)) == y for x, y in zip(xs, ys)):
            raise ArithmeticError('failed visible checks')
        return all(dsl.run(a, list(x)) == dsl.run(p, list(x)) for x in judge)
    return dict(mode=mode, first=strict(r['first']), selected=strict(r['answer']),
                status=r['status'], steps=r['steps'], queries=len(r['queries']),
                evaluations=r['evaluations'], seconds=elapsed)


if __name__ == '__main__':
    data = {}
    with ProcessPoolExecutor(5) as pool:
        for length in (5, 25):
            cases = list(tasks(671353+length, [length]*48, 69, holdout=True))
            data[length] = list(pool.map(run, [(c, m) for c in cases for m in range(3)]))
    print(json.dumps(data, allow_nan=False, separators=(',', ':')))
