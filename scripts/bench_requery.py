"""Offline evaluation. Separate acquisition answers from the final independent tests."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import sys
import json
import numpy as np
import dsl
from bench_feedback import tasks
from axiom_loop.investigation.bridge import engine, propose
from axiom_loop.investigation.requery import menu, context, target, assessment, fit


def repair(args):
    exe, depth, width, jobs = args
    start = perf_counter()
    attempts = propose(exe, [r[0] for r in jobs], width=width, depth=depth,
                       budget=width*24*depth+24000, bridge=True, mode=1)
    elapsed = perf_counter()-start
    results = []
    for r, (_, public, probes, p, judge) in zip(attempts, jobs, strict=True):
        samples = public+list(probes)
        expected = [dsl.run(p, list(x)) for x in samples]
        winner = next((a for a in r['fits'] if all(dsl.run(a, list(x)) == y
                       for x,y in zip(samples, expected))), None)
        hits = 0 if not winner else sum(dsl.run(p, list(x)) == dsl.run(winner, list(x)) for x in judge)
        results.append((int(winner is not None), hits, r['steps']))
    return elapsed, results


def collect(data, exe, workers):
    all_rows = {}
    records = {}
    for training, seed, lengths, n, width in (
            (True, 296121, (4, 6, 9, 15, 25), 96, 96), (False, 7123878, (5, 25), 160, 384)):
        for depth in lengths:
            blocks = [b for b in data if b['width']==width and b['depth']==depth]
            count = 24 if training else 69
            cases = list(tasks(seed+depth, [depth]*n, count, holdout=not training))
            arms = [t for b in blocks for t in b['trials'] if t['enabled']]
            rows = [r for t in arms for r in t['pool']]
            record = {}
            for flag in ([True] if training else [True, False]):
                trials = [t for b in blocks for t in b['trials'] if t['enabled']==flag]
                pool = [r for t in trials for r in t['pool']]
                record['bridge' if flag else 'exact'] = dict(
                    first=sum(r['matches'][:1]==[count] for r in pool),
                    any_correct=sum(count in r['matches'] for r in pool),
                    fits=sum(bool(r['fits']) for r in pool), steps=sum(r['steps'] for r in pool),
                    joins=sum(r['joins'] for r in pool), seconds=sum(t['seconds'] for t in trials))
            filtered, work = [], []
            for i, (r, (xs, p, judge)) in enumerate(zip(rows, cases, strict=True)):
                def observe(q):
                    if q in judge:
                        raise ValueError('judge leakage')
                    return dsl.run(p, list(q))
                ys = list(map(observe, xs))
                candidates = [tuple(p) for p in r['fits']]
                first = candidates[0] if candidates else ()
                probes = menu(seed+depth*1000+i,exclude=xs)
                x = context(xs, ys, first, probes, candidates)
                y = np.array([target(first, qs, list(map(observe, qs))) for qs in probes])
                values = np.zeros((len(probes), 4))
                for j, qs in enumerate(probes):
                    answer, req, _ = assessment(xs,ys,candidates,qs,observe)
                    if answer is not None:
                        values[j] = [1,r['matches'][candidates.index(answer)],0,0]
                    elif req is not None:
                        work.append(((len(filtered),j), (req, xs, qs, p, judge)))
                filtered.append((x, y, values, count))
            blocks = [(exe, depth, width, [item for _, item in work[i:i+8]])
                      for i in range(0,len(work),8)]
            replies = list(workers.map(repair, blocks))
            for (index, _), vals in zip(work, [r for _, batch in replies for r in batch], strict=True):
                i, j = index
                filtered[i][2][j] = [*vals, 1]
            record.update(tasks=n, all_action_repairs=len(work),
                          all_action_repair_seconds=sum(t for t, _ in replies))
            key = 'train' if training else str(depth)
            records[('train_' if training else 'test_')+str(depth)] = record
            all_rows.setdefault(key, []).extend(filtered)
    return all_rows, records


def run(path):
    with open(path) as f:
        data = json.load(f)
    with engine() as exe, ProcessPoolExecutor(5) as pool:
        rows, search = collect(data, exe, pool)
    x = np.stack([r[0] for r in rows['train']])
    y = np.stack([r[1] for r in rows['train']])
    reward = np.stack([r[2][:, 1]/r[3] for r in rows['train']])
    # Strict reward dominates partial credit. Only training outcomes are visible.
    reward = .25*reward + .75*(reward==1)
    deployments = {}
    for seed in (79, 83, 89):
        result = {}
        for representation in ('raw','predictive','shuffled'):
            predictor, models, ledger = fit(x,y,reward,seed,representation=representation)
            report = dict(ledger=ledger)
            for length in ('5','25'):
                test = rows[length]
                ctx = np.stack([r[0] for r in test])
                z = np.tanh(predictor.encode(ctx))
                choices = {k: (z@w).argmax(1) for k,w in models.items()}
                choices['random_lists'] = np.zeros(len(ctx), dtype=int)
                choices['structural'] = np.full(len(ctx), 3, dtype=int)
                oracle = np.stack([r[2] for r in test])
                report[length] = {}
                for name, ids in choices.items():
                    a = oracle[np.arange(len(test)), ids]
                    report[length][name] = dict(correct=int((a[:,1]==69).sum()), returned=int(a[:,0].sum()),
                                                labels=len(test)*2, paired_strict=(a[:,1]==69).astype(int).tolist(), extra_steps=int(a[:,2].sum()),
                                                restarts=int(a[:,3].sum()))
            result[representation] = report
        deployments[seed] = result
    return dict(search=search, policies=deployments)


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1]), separators=(',', ':'), allow_nan=False))
