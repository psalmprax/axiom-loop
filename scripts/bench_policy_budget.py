"""Independent, equal CPU-time post-training study on a fresh program sample."""
import json
from time import process_time_ns
import numpy as np
from bench_predictive_queries import data, assess, paired
from axiom_loop.investigation.predictive_queries import (
    pretrain, softmax, supervised, relative_update)


def timed(z, utility, reward, start, mode, seed, budget_ns=250_000_000):
    """Stop at a mini-batch boundary. Charge all sampling and optimization CPU time.

    Data, teacher labels and reward tables are cached before timing for every
    arm. This compares post-training on a static dataset, not online oracle cost.
    """
    if mode not in ('sft', 'rloo', 'group') or budget_ns <= 0:
        raise ValueError("invalid arm or budget")
    rng = np.random.default_rng(seed)
    w = start.copy()
    steps = batches = groups = mixed = lookups = 0
    begin = process_time_ns()
    while True:
        batch = rng.integers(len(z), size=32)
        x = z[batch]
        if mode == 'sft':
            w = supervised(x, utility[batch], w)
            steps += 1
            lookups += len(x)*x.shape[1]
        else:
            p, ref = softmax(x@w), softmax(x@start)
            draws = rng.random((len(x), 8, 1))
            actions = (draws > np.cumsum(p, axis=1)[:, None, :]).sum(axis=2).clip(max=p.shape[1]-1)
            r = np.take_along_axis(reward[batch], actions, axis=1)
            groups += len(x)
            mixed += int(np.count_nonzero(np.ptp(r, axis=1)))
            lookups += r.size
            for _ in range(3 if mode == 'group' else 1):
                w += .25*relative_update(x, w, ref, p, actions, r, mode)
                steps += 1
        batches += 1
        elapsed = process_time_ns()-begin
        if elapsed >= budget_ns:
            break
    return w, dict(steps=steps, batches=batches, groups=groups, mixed=mixed,
                   label_lookups=lookups, elapsed_ns=elapsed, budget_ns=budget_ns)


def run():
    train, test = data(641011, 3, 1536), data(841011, 4, 512)
    records = []
    for i, seed in enumerate((131, 132, 133)):
        model = pretrain(train['x'], train['y'], seed)
        x, y = model.encode(train['x']), model.encode(test['x'])
        start = supervised(x, train['utility'], np.zeros(x.shape[-1]), 10)
        methods = ['sft', 'rloo', 'group']
        rows = {'start': assess(test, y@start), 'longest': assess(test, test['x'][:, :, 0]),
                'exhaustive': assess(test, np.zeros(y.shape[:2]), 12)}
        for m in methods:
            timed(x, train['utility'], train['rewards'], start, m, seed, 2_000_000)
        for m in methods[i:]+methods[:i]:
            w, times = timed(x, train['utility'], train['rewards'], start, m, seed)
            rows[m] = dict(**assess(test, y@w), **times)
        pairs = {m: paired(rows[m]['hits'], rows['sft']['hits']) for m in methods[1:]}
        for v in rows.values():
            del v['hits']
        records.append(dict(seed=seed, results=rows, vs_sft=pairs))
    return dict(train_tasks=len(train['x']), test_tasks=len(test['x']), runs=records)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
