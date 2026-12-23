"""One-probe ambiguity with held-out DSL program lengths and independent semantics."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random

import numpy as np
import dsl
from axiom_loop import vocab
from axiom_loop.investigation.predictive_queries import (
    Predictor, describe, observation, pretrain, compare, supervised, select_probe)
from axiom_loop.research.verify import execute


def checked(p, x):
    result = execute(p, x)
    if result != dsl.run(p, x):
        raise ArithmeticError("independent interpreter mismatch")
    return None if result is None else tuple(result)


def data(seed, length, count):
    if dsl.NAMES != vocab.NNPS_OPS:
        raise ValueError("language changed")
    rng = random.Random(seed)
    visible = [[0, 1], [1, 0]]
    groups = defaultdict(list)
    # Training and challenge programs have disjoint lengths. Uniform sampling
    # from programs in eligible buckets, then seven distinct distractors.
    for index in rng.sample(range(24**length), min(24000, 24**length)):
        p = tuple(index//24**j % 24 for j in range(length))
        key = tuple(checked(p, x) for x in visible)
        if None not in key:
            groups[key].append(p)
    pool = [(key, p) for key, group in groups.items() if len(group) >= 8 for p in group]
    rows, tasks = [], []
    skipped = 0
    judge = random.Random(seed+10**6)
    rng.shuffle(pool)
    for key, source in pool:
        beam = rng.sample(groups[key], 8)
        if source not in beam:
            beam[rng.randrange(8)] = source
        queries = []
        while len(queries) < 12:
            q = [rng.randint(-5, 5) for _ in range(rng.randint(1, 9))]
            if q not in queries and q not in visible:
                queries.append(q)
        inputs = [[judge.randint(-5, 5) for _ in range(judge.randint(1, 9))] for _ in range(24)]
        answers = [[checked(p, q) for p in beam] for q in queries]
        truth = [[checked(p, q) for q in inputs] for p in beam]
        if any(None in a for a in answers+truth):
            skipped += 1
            continue
        tasks.append((beam, queries))
        target = beam.index(source)
        picks = [a.index(a[target]) for a in answers]
        rows.append((describe(beam, queries), [observation(a) for a in answers],
                     [len(set(a)) for a in answers],
                     [int(truth[j] == truth[target]) for j in picks],
                     [int(j == target) for j in picks], int(truth[0] == truth[target])))
        if len(rows) == count:
            break
    if len(rows) != count:
        raise ValueError("inadequate pool")
    x, y, utility, rewards, exact, first = map(np.asarray, zip(*rows))
    return dict(x=x, y=y, utility=utility, rewards=rewards, exact=exact, first=first,
                excluded=skipped, eligible=len(pool), length=length, tasks=tasks)


def assess(d, scores, top=1):
    """Shortlist by the model. Rerank only the selected probes by exact split count."""
    if not 1 <= top <= d['utility'].shape[1] or not np.isfinite(scores).all():
        raise ValueError("invalid ranking")
    rows = np.arange(len(scores))
    choices = np.argsort(-scores, axis=1, kind='stable')[:, :top]
    rerank = np.take_along_axis(d['utility'], choices, axis=1)
    pick = choices[rows, rerank.argmax(axis=1)]
    hits = d['rewards'][rows, pick]
    return dict(correct=int(hits.sum()), exact=int(d['exact'][rows, pick].sum()),
                mean_classes=float(d['utility'][rows, pick].mean()), executions=top*8,
                hits=hits)


def early_stop(d, scores):
    used = hits = perfect = 0
    for i, (programs, queries) in enumerate(d['tasks']):
        pick, _, executions = select_probe(programs, queries, scores[i], execute)
        if d['utility'][i, pick] != d['utility'][i].max():
            raise ArithmeticError('suboptimal split')
        hits += int(d['rewards'][i, pick])
        perfect += int(d['utility'][i, pick] == 8)
        used += executions
    if hits != assess(d, np.zeros(scores.shape), 12)['correct']:
        raise ArithmeticError('early stop changed accuracy')
    return dict(correct=hits, perfect=perfect, executions=used)


def paired(a, b):
    # Paired resampling over generated episodes, conditional on this beam generator.
    delta = a-b
    rng = np.random.default_rng(5011)
    means = rng.choice(delta, (3000, len(delta))).mean(axis=1)
    return dict(wins=int((delta > 0).sum()), losses=int((delta < 0).sum()),
                delta=float(delta.mean()), interval=np.quantile(means, [.025, .975]).tolist())


def evaluate(train, test, seed, directory):
    x, y, tx, ty = train['x'], train['y'], test['x'], test['y']
    model, control = (pretrain(x, y, seed, shuffle=s) for s in (False, True))
    z = model.encode(x)
    weights, ledger = compare(z, train['utility'], train['rewards'], seed)
    if directory:
        path = directory/f'query_{seed}.npz'
        np.savez_compressed(path, **vars(model), **weights)
        with np.load(path, allow_pickle=False) as archive:
            restored = Predictor(**{k: archive[k] for k in vars(model)})
            if not np.array_equal(model.encode(tx), restored.encode(tx)):
                raise ArithmeticError('checkpoint replay mismatch')
            model = restored
            weights = {k: archive[k] for k in weights}
    latent = model.encode(tx)
    results = {name: assess(test, latent@w) for name, w in weights.items()}
    w = supervised(control.encode(x), train['utility'], np.zeros(z.shape[-1]), 10)
    results['shuffled'] = assess(test, control.encode(tx)@w)
    raw = (x-model.mean)/model.scale
    base = supervised(raw, train['utility'], np.zeros(raw.shape[-1]), 10)
    results['direct'] = assess(test, ((tx-model.mean)/model.scale)@base)
    results['longest'] = assess(test, tx[:, :, 0])
    results['random'] = assess(test, np.random.default_rng(seed).random(tx.shape[:2]))
    results['all'] = assess(test, np.zeros(tx.shape[:2]), 12)
    for top in (2, 4):
        results['latent_'+str(top)] = assess(test, latent@weights['start'], top)
        results['length_'+str(top)] = assess(test, tx[:, :, 0], top)
    early = {name: early_stop(test, scores) for name, scores in
             [('latent', latent@weights['start']), ('longest', tx[:, :, 0]),
              ('direct', ((tx-model.mean)/model.scale)@base), ('input', np.zeros(tx.shape[:2]))]}
    pairs = {a+'_vs_'+b: paired(results[a]['hits'], results[b]['hits'])
             for a, b in [('start', 'shuffled'), ('start', 'direct'), ('start', 'longest'),
                          ('group', 'sft'), ('rloo', 'sft'), ('latent_2', 'length_2'),
                          ('latent_4', 'all')]}
    for result in results.values():
        del result['hits']
    return dict(seed=seed, predictor=model.stats(tx, ty), shuffled=control.stats(tx, ty),
                training=ledger, results=results, paired=pairs, early=early)


def run(directory=None):
    train = data(218352, 3, 1536)
    test = data(318352, 4, 512)
    if directory:
        directory.mkdir(parents=True, exist_ok=True)
    def summary(d):
        return dict(length=d['length'], eligible=d['eligible'], excluded=d['excluded'],
                    tasks=len(d['x']), no_query=int(d['first'].sum()),
                    mixed_possible=int(np.ptp(d['rewards'], axis=1).sum()),
                    no_success=int((d['rewards'].max(axis=1) == 0).sum()))
    return dict(train=summary(train), test=summary(test),
                dsl_sha256=sha256(Path(dsl.__file__).read_bytes()).hexdigest(),
                runs=[evaluate(train, test, seed, directory) for seed in (121, 122, 123)])


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--checkpoints', type=Path)
    print(json.dumps(run(parser.parse_args().checkpoints), indent=2, allow_nan=False))
