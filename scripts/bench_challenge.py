"""Fresh tasks with shared forward search and different rules for using two labels."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import json
from bench_feedback import tasks, dsl
from axiom_loop.investigation.feedback_search import beam, challenge, distinguish


def one(case):
    xs, p, judge = case
    def oracle(q):
        if q in judge:
            raise ValueError('judge input leaked')
        return dsl.run(p, list(q))
    ys = list(map(oracle, xs))
    t = perf_counter()
    fits, steps = beam(xs, ys, width=32, depth=len(p), backward=4, affine=True)
    data = dict(search_seconds=perf_counter()-t, steps=steps)
    def strict(a):
        if not a:
            return False
        if not all(dsl.run(a, list(x)) == y for x, y in zip(xs, ys)):
            raise ArithmeticError('visible mismatch')
        return all(dsl.run(a, list(x)) == dsl.run(p, list(x)) for x in judge)
    data['first'] = strict(fits[0] if fits else None)
    for name, run, field in [('unique', distinguish, 'answer'), ('challenge', challenge, 'provisional')]:
        start = perf_counter()
        options = dict(depth=len(p)) if name == 'challenge' else {}
        r = run(fits, xs, ys, observe=oracle, budget=2, seed=20292, **options)
        elapsed = perf_counter()-start
        word = r[field]
        if word and not all(y is None or dsl.run(word, list(x)) == list(y) for x, y in r['queries']):
            raise ArithmeticError('query mismatch')
        data[name] = dict(seconds=elapsed, returned=bool(word), correct=strict(word),
                          queries=len(r['queries']), evaluations=r['evaluations'],
                          mutations=r.get('mutations', 0), status=r['status'])
    return data


if __name__ == '__main__':
    data = {}
    with ProcessPoolExecutor(5) as pool:
        for length in (5, 25):
            data[length] = list(pool.map(one, tasks(7711820+length, [length]*48, 69, holdout=True)))
    print(json.dumps(data, allow_nan=False, separators=(',', ':')))
