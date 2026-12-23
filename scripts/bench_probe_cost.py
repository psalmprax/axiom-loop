"""Measure selection only. Generation, training and the external oracle are excluded."""
import json
from statistics import median
from time import perf_counter_ns
from bench_predictive_queries import data, execute
from axiom_loop.investigation.predictive_queries import select_probe


def full(beam, queries):
    # Plain Python baseline, same answer semantics and canonical tie order.
    best = None
    for j, q in enumerate(queries):
        answers = [execute(p, q) for p in beam]
        classes = len(set(map(tuple, answers)))
        if best is None or classes > best[0]:
            best = classes, j, answers
    return best[1], best[2], len(beam)*len(queries)


def early(beam, queries):
    return select_probe(beam, queries, list(map(len, queries)), execute)


def measure(seed):
    sample = data(seed, 4, 512)
    records = {}
    def run(method):
        start = perf_counter_ns()
        out = [method(*task) for task in sample['tasks']]
        elapsed = (perf_counter_ns()-start)/1e6
        score = sum(int(sample['rewards'][i, j]) for i, (j, _, _) in enumerate(out))
        for i, (j, answers, _) in enumerate(out):
            utility = sample['utility'][i]
            if len(set(map(tuple, answers))) != max(utility) or utility[j] != max(utility):
                raise ArithmeticError('split changed')
            if max(utility) < 8 and j != utility.argmax():
                raise ArithmeticError('noncanonical tie')
        return elapsed, dict(executions=sum(row[2] for row in out), correct=score)
    for f in (full, early):
        _, records[f.__name__] = run(f)
        records[f.__name__]['ms'] = []
    if records['early']['correct'] != records['full']['correct']:
        raise ArithmeticError("changed outcomes")
    for j in range(10):
        for f in ((full, early) if j%2 else (early, full)):
            ms, _ = run(f)
            records[f.__name__]['ms'].append(ms)
    return dict(seed=seed, tasks=len(sample['tasks']), **records,
                median_ratio=median(records['full']['ms'])/median(records['early']['ms']))


if __name__ == '__main__':
    print(json.dumps([measure(s) for s in (318352, 958630)], indent=2))
