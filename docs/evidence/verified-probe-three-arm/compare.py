import os, json, random, time, sys, hashlib, subprocess, statistics as stats
from pathlib import Path
import dsl
from bench_verified_probe_loop import load_panel, deploy, execute
root=Path(__file__).parent
plan=json.loads((root/'plan.json').read_text())
modes=plan['modes']; rng=random.Random(plan['timing_order_seed'])
dest=root/'receipt.json'
assert not dest.exists()
rows=[]
for seed in plan['seeds']:
    panel=load_panel((seed,plan['length'],plan['tasks_per_seed']))
    for idx,(programs,queries,truths) in enumerate(panel):
        for heuristic in plan['policies']:
            for src in range(8):
                rec={'seed':seed,'task':idx,'source':src,'policy':heuristic or 'exact','runs':{m:[] for m in modes}}
                expected=None
                for rep in range(plan['repeats']):
                    order=modes[:];rng.shuffle(order)
                    for mode in order:
                        calls=[]
                        def observe(q):
                            calls.append(tuple(q))
                            ext=dsl.run(programs[src],list(q))
                            assert execute(programs[src],q)==ext
                            return ext
                        start=time.perf_counter_ns()
                        result=deploy(programs,queries,observe,heuristic=heuristic,planning=mode)
                        elapsed=time.perf_counter_ns()-start
                        n=result.pop('executions')
                        answer=result['answer']
                        correct=answer is not None and truths[programs.index(answer)]==truths[src]
                        outcome=(result,calls,correct)
                        if expected is None: expected=outcome
                        assert outcome==expected,(seed,idx,src,mode,outcome,expected)
                        rec['runs'][mode].append({'evaluations':n,'elapsed_ns':elapsed,'observer_calls':len(calls),'order':order.index(mode)})
                rec['correct']=expected[2]
                for mode in modes:
                    assert len({r['evaluations'] for r in rec['runs'][mode]})==1
                rows.append(rec)
    print('done',seed,len(rows),flush=True)
def summary(group):
    result={}
    for mode in modes:
        runs=[r['runs'][mode] for r in group]
        result[mode]={'cases':len(group),'evaluations':sum(r[0]['evaluations'] for r in runs),
                      'observer_calls':sum(r[0]['observer_calls'] for r in runs),
                      'first_sum_ms':sum(r[0]['elapsed_ns'] for r in runs)/1e6,
                      'repeat_sum_ms':sum(sum(i['elapsed_ns'] for i in r[1:]) for r in runs)/1e6,
                      'median_first_us':stats.median(r[0]['elapsed_ns'] for r in runs)/1e3,
                      'median_repeat_us':stats.median(i['elapsed_ns'] for r in runs for i in r[1:])/1e3,
                      'correct':sum(r['correct'] for r in group)}
    for segment,indices in [('first',[0]),('repeat',[1,2])]:
        ratios=[sum(r['runs']['incremental'][i]['elapsed_ns'] for i in indices)/sum(r['runs']['lazy'][i]['elapsed_ns'] for i in indices) for r in group]
        result['incremental_vs_lazy_'+segment]={'median_ratio':stats.median(ratios),'wins':sum(x<1 for x in ratios),'losses':sum(x>1 for x in ratios)}
    return result
meta={'plan':plan,'plan_sha256':hashlib.sha256((root/'plan.json').read_bytes()).hexdigest(),'loop_commit':subprocess.check_output(['git','-C',str(root/'repo'),'rev-parse','HEAD'],text=True).strip(),'scientia_commit':subprocess.check_output(['git','-C',str(root/'scientia'),'rev-parse','HEAD'],text=True).strip(),'python':sys.version,'platform':os.uname().machine}
report={'meta':meta,'all':summary(rows),'by_policy':{p:summary([r for r in rows if r['policy']==p]) for p in ['exact','longest']},'by_seed':{str(s):summary([r for r in rows if r['seed']==s]) for s in plan['seeds']},'rows':rows}
dest.write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
