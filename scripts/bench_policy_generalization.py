"""Fresh AXIOM-LOOP comparison. Rank on three-operation data, validate at
length four and evaluate against unseen length-five programs.
"""
import json
from statistics import median
from time import perf_counter_ns
import numpy as np
from bench_predictive_queries import data, assess, paired
from axiom_loop.research.verify import execute
from axiom_loop.investigation.predictive_queries import (
    describe, pretrain, supervised, compare, select_probe)
from axiom_loop.investigation.probe_utility import diversity, utility_head

SEEDS = (745, 746, 747)


def train(d, seed):
    x, y = d['x'], d['y']
    model, control = [pretrain(x, y, seed, shuffle=s) for s in (False, True)]
    z = model.encode(x)
    w, ledger = compare(z, d['utility'], d['rewards'], seed)
    w['perfect'] = utility_head(z, d['utility'])
    direct = supervised((x-model.mean)/model.scale, d['utility'], np.zeros(x.shape[-1]), 10)
    shuffled = supervised(control.encode(x), d['utility'], np.zeros(z.shape[-1]), 10)
    return model, control, w, direct, shuffled, ledger


def predictors(fitted):
    model, control, w, direct, shuffled, _ = fitted
    ranking = {'longest': lambda b, q: list(map(len, q)),
               'diverse': lambda b, q: diversity(q),
               'direct': lambda b, q: ((describe(b, q)-model.mean)/model.scale)@direct,
               'shuffled': lambda b, q: control.encode(describe(b, q))@shuffled}
    for name in w:
        ranking[name] = lambda b, q, k=name: model.encode(describe(b, q))@w[k]
    return ranking


def exact_eval(d, fn):
    # Include feature extraction, prediction, Python overhead and execution.
    start = perf_counter_ns()
    rows = []
    for beam, menu in d['tasks']:
        score = fn(beam, menu)
        action, answers, calls = select_probe(beam, menu, score, execute)
        rows.append((score, action, answers, calls))
    elapsed = (perf_counter_ns()-start)/1e6
    for i, (_, pick, answers, _) in enumerate(rows):
        table = d['utility'][i]
        if (table[pick] != table.max() or len(set(map(tuple, answers))) != table.max()
                or (table[pick] < 8 and table.argmax() != pick)):
            raise ArithmeticError('failed exact selection')
    return np.array([s for s, *_ in rows]), np.array([r[-1] for r in rows]), elapsed


def fast_scores(d, fitted):
    model, control, w, direct, shuffled, _ = fitted
    z = model.encode(d['x'])
    return dict(longest=d['x'][:, :, 0], diverse=np.asarray([diversity(q) for _, q in d['tasks']]),
                direct=((d['x']-model.mean)/model.scale)@direct,
                shuffled=control.encode(d['x'])@shuffled, **{k: z@v for k, v in w.items()})


def evaluate(d, fitted, timed):
    scores = fast_scores(d, fitted)
    frozen = {k: assess(d, s) for k, s in scores.items()}
    policy = predictors(fitted)
    work, medians = {}, {}
    samples = {k: [] for k in scores}
    # The first seed also measures actual online selection including features.
    if timed:
        for i in range(4):
            names = list(scores)
            for name in names[i:]+names[:i]:
                actual, used, t = exact_eval(d, policy[name])
                if not np.allclose(scores[name], actual):
                    raise ArithmeticError('batched and online scores disagree')
                if i:
                    samples[name].append(t)
                work[name] = used
        medians = {k: median(s) for k, s in samples.items()}
    else:
        for name, s in scores.items():
            work[name] = np.asarray([select_probe(b, q, ranks, execute)[2]
                                     for (b, q), ranks in zip(d['tasks'], s)])
    exact = assess(d, np.zeros_like(d['utility']), top=12)
    model, control = fitted[:2]
    h = {k: v.pop('hits') for k, v in frozen.items()}
    return dict(tasks=len(d['x']), excluded=d['excluded'], exact_hits=exact['correct'],
                baseline_calls=len(d['x'])*96, predictor=model.stats(d['x'], d['y']),
                shuffled=control.stats(d['x'], d['y']), single_probe=frozen,
                vs_supervised={k: paired(h[k], h['sft']) for k in ('rloo','group','perfect')},
                exact_calls={k: int(v.sum()) for k, v in work.items()},
                calls_saved_vs_longest={k: paired(work['longest'], v) for k, v in work.items()},
                elapsed_ms=samples if timed else {}, median_ms=medians)


def run():
    world = data(5319201, 3, 1536)
    dev = data(5319202, 4, 256)
    trained = [train(world, s) for s in SEEDS]
    val = evaluate(dev, trained[0], True)
    # Choose only on length four. Require equal optimal-split quality, no
    # additional executions and a ten percent median latency advantage.
    base = val['median_ms']['longest']
    calls = val['exact_calls']['longest']
    eligible = [k for k, t in val['median_ms'].items() if
                val['exact_calls'][k] <= calls and t <= .9*base]
    selection = min(eligible, key=val['median_ms'].get) if eligible else 'longest'
    results = []
    for sample_seed in (5319212, 5319213):
        test = data(sample_seed, 5, 384)
        studies = [dict(seed=s, **evaluate(test, obj, i == 0))
                   for i, (s, obj) in enumerate(zip(SEEDS, trained))]
        results.append(dict(sample_seed=sample_seed, studies=studies))
    return dict(eligible=eligible, selected=selection, validation=val,
                training=[x[-1] for x in trained], results=results)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
