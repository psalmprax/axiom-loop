"""Finite exact policy refinement with frozen validation and post-freeze holdout.

Run with SCIENTIA-X src on PYTHONPATH. Uses the actual sequential_probe.deploy
entry point. A separate public DSL interpreter supplies the observer and judge.
No learning parameters are fitted; development and validation have fixed seeds.
"""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter
import random

import dsl
from bench_predictive_queries import data
from axiom_loop.investigation.sequential_probe import deploy
from axiom_loop.research.verify import execute

POLICIES = (None, 'longest')
CANDIDATES = ('lazy', 'bounded', 'incremental')
DEVELOPMENT = (627231, 3, 64)
VALIDATION = (627232, 4, 192)
HOLDOUT = ((627233, 5, 192), (627234, 5, 192))
BASELINE = 'b574ad7af663c095883bc000ce8b9d85203bff75'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def identity():
    files = ('axiom_loop/investigation/sequential_probe.py',
             'axiom_loop/investigation/verified_probe_plan.py',
             'axiom_loop/research/verify.py', 'scripts/bench_predictive_queries.py',
             'scripts/bench_verified_probe_loop.py')
    return {'baseline_commit': BASELINE, 'files': {p: sha(p) for p in files},
            'independent_dsl_sha256': sha(dsl.__file__),
            'development': DEVELOPMENT, 'validation': VALIDATION, 'holdout': HOLDOUT,
            'policies': ['exact', 'longest'], 'candidate_order': CANDIDATES}


def save(path, receipt):
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False)+'\n')
    tmp.replace(path)


def load_panel(spec):
    seed, length, count = spec
    g = random.Random(seed+38911)
    rows = []
    for programs, queries in data(seed,length,count)['tasks']:
        # Fresh judge probes are never passed to deploy. Compare outputs on all
        # possible target indices, rather than only the generator's chosen source.
        judge = [tuple(g.randint(-9,9) for _ in range(g.randint(1,9))) for _ in range(32)]
        truths = []
        for p in programs:
            out = [dsl.run(p, list(q)) for q in judge]
            if any(execute(p,q)!=y for q,y in zip(judge,out)):
                raise ArithmeticError('independent judge mismatch')
            truths.append(out)
        rows.append((programs,queries,truths))
    return rows


def evaluate(rows, mode, reference=None):
    results = []; metrics = {}; begin = perf_counter()
    for heuristic in POLICIES:
        label = 'exact' if heuristic is None else heuristic
        m = dict(executions=0, answers=0, cases=0, judge_predictions=0,
                 mismatches=0, observation_calls=0)
        for programs,queries,truth in rows:
            for src in range(8):
                calls = []
                def observe(q):
                    calls.append(tuple(q))
                    external = dsl.run(programs[src], list(q))
                    if execute(programs[src],q) != external:
                        raise ArithmeticError('independent observer mismatch')
                    return external
                result = deploy(programs,queries,observe,heuristic=heuristic,planning=mode)
                work = result.pop('executions')
                m['executions'] += work
                m['cases'] += 1
                m['observation_calls'] += len(calls)
                answer = result['answer']
                success = answer is not None and truth[programs.index(answer)] == truth[src]
                m['answers'] += int(success)
                m['judge_predictions'] += 32
                outcome = (result,calls,success)
                if reference is not None and reference[len(results)] != outcome:
                    m['mismatches'] += 1
                results.append(outcome)
        metrics[label] = m
    return {'policies':metrics,'executions':sum(m['executions'] for m in metrics.values()),
            'mismatches':sum(m['mismatches'] for m in metrics.values()),
            'seconds':perf_counter()-begin}, results


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--receipt',type=Path,required=True)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--stop-after-validation',action='store_true')
    args=parser.parse_args()
    ident=identity()
    if args.resume:
        receipt=json.loads(args.receipt.read_text())
        if receipt['identity']!=json.loads(json.dumps(ident)):
            raise ValueError('checkpoint identity changed')
    else:
        if args.receipt.exists():
            raise ValueError('receipt exists; use --resume')
        receipt=dict(identity=ident,rounds=[],incumbent='legacy',selection_frozen=False,
                     limitations=['Finite candidate family, not a global search lower bound.',
                                  'Same classical interpreter policy: no neural/quantum advantage asserted.',
                                  'Judge agreement is on finite generated DSL probes, not all inputs.',
                                  'Elapsed time is descriptive, not selection criterion.'])
        save(args.receipt,receipt)
    if not receipt['selection_frozen']:
        dev=load_panel(DEVELOPMENT); val=load_panel(VALIDATION)
        dm,dr=evaluate(dev,'legacy');vm,vr=evaluate(val,'legacy')
        receipt['baseline']={'development':dm,'validation':vm}
        best=vm if not receipt['rounds'] else receipt['rounds'][-1]['incumbent_metrics']
        for mode in CANDIDATES[len(receipt['rounds']):]:
            d,_=evaluate(dev,mode,dr);v,_=evaluate(val,mode,vr)
            admitted=(d['mismatches']==v['mismatches']==0 and
                      all(v['policies'][p]['executions']<=best['policies'][p]['executions']
                          for p in v['policies']) and v['executions']<best['executions'])
            if admitted:
                receipt['incumbent']=mode
                best=v
            receipt['rounds'].append(dict(candidate=mode,development=d,validation=v,
                                          accepted=admitted,incumbent=receipt['incumbent'],
                                          incumbent_metrics=best))
            save(args.receipt,receipt)
        receipt['selection_frozen']=True
        receipt['plateau_criterion']='Finite ordered exact refinements exhausted; strict reduction required in total validation executions with no policy regressions.'
        save(args.receipt,receipt)
    if args.stop_after_validation:
        return
    if 'holdout' not in receipt:
        held=[]
        for spec in HOLDOUT:
            rows=load_panel(spec)
            baseline,ref=evaluate(rows,'legacy')
            selected,_=evaluate(rows,receipt['incumbent'],ref)
            held.append(dict(spec=spec,baseline=baseline,selected=selected))
        accepted=all(h['selected']['mismatches']==0 and
                     all(h['selected']['policies'][p]['executions']<=h['baseline']['policies'][p]['executions']
                         for p in h['baseline']['policies']) for h in held)
        receipt['holdout']=held
        receipt['accepted']=accepted
        # Held-out failure reverts only; it must never pick another challenger.
        receipt['final_identity']=receipt['incumbent'] if accepted else 'legacy'
        save(args.receipt,receipt)
    print(json.dumps({'selection':receipt['incumbent'],'final':receipt['final_identity'],
                      'accepted':receipt['accepted'],'receipt':str(args.receipt)}))


if __name__=='__main__':
    main()
