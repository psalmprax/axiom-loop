"""Compare the CPU process rankers on shared unseen programs and independent DSL replay."""
from collections import Counter
import json
import random
from time import perf_counter
import dsl
from axiom_loop.investigation.feedback_search import solve
from axiom_loop.investigation.feedback_training import train


def tasks(seed, schedule, hidden, *, holdout=False):
    rng = random.Random(seed)
    def row():
        return tuple(rng.randint(-9, 9) for _ in range(rng.randint(6, 9)))
    for length in schedule:
        while True:
            # Hold out the entire family with the rotate operation.
            p = [rng.randrange(23) for _ in range(length)]
            if holdout:
                p[rng.randrange(length)] = 23
            xs = [row() for _ in range(5)]
            ys = [dsl.run(p, list(x)) for x in xs]
            if (None in ys or sum(map(bool, ys)) < 4 or sum(map(len, ys)) < 6
                    or len(set(map(tuple, ys))) < 3 or max(abs(v) for y in ys for v in y) > 999
                    or list(map(tuple, ys)) == xs):
                continue
            private = []
            for _ in range(hidden*3):
                q = row()
                if dsl.run(p, list(q)) is not None and q not in xs and q not in private:
                    private.append(q)
                if len(private) == hidden:
                    break
            if len(private) == hidden:
                yield xs, tuple(p), private
                break


def trial(seed, width=12, inverse=0):
    models, counts = train(list(tasks(seed, [3, 5, 8, 12, 25]*8, 5)), seed)
    result = {}
    for length in (5, 25):
        cases = list(tasks(903207+length+100*inverse, [length]*12, 69, holdout=True))
        arms = {}
        for mode, rank in dict(plain=None, diverse=None, **models).items():
            records = Counter()
            start = perf_counter()
            for xs, p, judge in cases:
                def oracle(q):
                    if q in judge:
                        raise ValueError('query leaked into judge')
                    return dsl.run(p, list(q))
                ys = list(map(oracle, xs))
                r = solve(xs, ys, width=width, depth=length, observe=oracle, backward=inverse,
                          diverse=mode != 'plain', model=rank, seed=28199)
                records.update([r['status']])
                records.update(queries=len(r['queries']), steps=r['steps'], evaluations=r['evaluations'])
                for field in ('first', 'answer'):
                    a = r[field]
                    if not a:
                        continue
                    if any(dsl.run(a, list(x)) != y for x, y in zip(xs, ys)):
                        raise ArithmeticError('independent DSL disagreement')
                    if all(dsl.run(a, list(x)) == dsl.run(p, list(x)) for x in judge):
                        records[field] += 1
            arms[mode] = dict(seconds=perf_counter()-start, first=records['first'],
                              answer=records['answer'], **{k:v for k,v in records.items()
                                                        if k not in ('first','answer')})
        result[length] = arms
    return dict(seed=seed, training=counts, width=width, per_length=12, arms=result)


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    import sys
    from functools import partial
    run = partial(trial, inverse=4 if '--inverse' in sys.argv else 0)
    with ProcessPoolExecutor(3) as pool:
        print(json.dumps(list(pool.map(run, (14241, 14242, 14243))), indent=2, allow_nan=False))
