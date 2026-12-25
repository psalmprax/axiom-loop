"""Family-disjoint, attempt-budgeted scheduler and repository ablation."""
import argparse,json,time,statistics
from pathlib import Path
from .controller import run,training_rows,calibration,atomic,POLICIES
from .fixtures import fixture,TRAIN,TEST
from .model import resources

def benchmark(output,*,seeds=3,budget=8,test_seed=9000):
    st=time.perf_counter();records=[];transfer=[];training=[]
    for f in TRAIN:
        for i in range(seeds):
            c=fixture(f,1000+i)
            camp=run(c,policy='full_uniform',budget=budget*2,seed=1000+i)
            rows=training_rows(camp,f+':'+str(i));records+=rows
            training.append(dict(family=f,seed=1000+i,case=c.id,attempts=camp['attempts'],best=camp['best_resources']))
            good=sorted((e for e in camp['events'] if e['success'] and e['action']['path']),key=lambda e:(-e['gain'],len(e['action']['path'])))
            for e in good[:2]:
                path=e['action']['path']
                if path not in transfer:transfer.append(path)
    evaluation={p:[] for p in POLICIES};cases=[]
    for f in TEST:
        for i in range(seeds):
            c=fixture(f,test_seed+i);cases.append(dict(family=f,seed=test_seed+i,circuit=c.data(),id=c.id))
            for p in POLICIES:
                camp=run(c,policy=p,budget=budget,seed=test_seed+i,records=records,transfer=transfer)
                evaluation[p].append(dict(family=f,seed=test_seed+i,**camp))
            print(f,"seed",test_seed+i,"finished",flush=True)
    assert len({c['id'] for c in cases})==len(cases), 'duplicate held-out circuit'
    assert not {c['id'] for c in cases}&{c['case'] for c in training}, 'train-test circuit overlap'
    summary={}
    for p,camps in evaluation.items():
        changes=[(c['reference']['cost']-c['best_resources']['cost'])/max(1,c['reference']['cost']) for c in camps]
        summaries=dict(cases=len(camps),improved=sum(x>0 for x in changes),mean_relative_gain=statistics.mean(changes),mean_cost=statistics.mean(c['best_resources']['cost'] for c in camps),
              attempts=sum(c['attempts'] for c in camps),exact_attempts=sum(e['exact'] for c in camps for e in c['events']),
              unsupported_actions=sum(e['status']=='UNSUPPORTED' for c in camps for e in c['events']),
              verification_gate_evaluations=sum(c['initial_verification_gate_evaluations']+sum(e['verification_gate_evaluations'] for e in c['events']) for c in camps),
              cpu_seconds=sum(e['cpu_seconds'] for c in camps for e in c['events']),
              wall_seconds=sum(e['wall_seconds'] for c in camps for e in c['events']))
        summaries['family_gain']={f:statistics.mean(changes[i] for i,c in enumerate(camps) if c['family']==f) for f in TEST}
        summary[p]=summaries
    # Out-of-sample continuation calibration on complete observed route windows.
    cs=evaluation['full_uniform'];pair=[]
    for c in cs:
        events=c['events']
        for j,e in enumerate(events):
            h=e['prediction']['horizon'];same=[x for x in events[j:] if x['action']['method']==e['action']['method'] and x['status']!='UNSUPPORTED']
            if e['status']!='UNSUPPORTED' and len(same)>=h:
                pair.append((e['prediction']['path'],int(any(x['success'] for x in same[:h]))))
    cal=calibration(cs)
    cal['path']=dict(n=len(pair),brier=statistics.mean((p-y)**2 for p,y in pair) if pair else None,observed_rate=statistics.mean(y for p,y in pair) if pair else None,
                     mean_prediction=statistics.mean(p for p,y in pair) if pair else None,condition='complete observed same-method windows only; censored windows excluded')
    out=dict(schema=1,domain='synthetic bounded monomial circuits',budget_metric='candidate attempts cap, not equal wall time or verification operations',budget=budget,test_seed=test_seed,
             training_families=TRAIN,test_families=TEST,training=training,training_records=records,transfer_paths=transfer,cases=cases,
             summary=summary,calibration=cal,evaluation=evaluation,wall_seconds=time.perf_counter()-st)
    atomic(output,out)
    print(json.dumps(dict(summary=summary,calibration=cal,seconds=out['wall_seconds']),indent=2),flush=True)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--seeds',type=int,default=3);p.add_argument('--budget',type=int,default=8);p.add_argument('--test-seed',type=int,default=9000)
    a=p.parse_args();benchmark(a.output,seeds=a.seeds,budget=a.budget,test_seed=a.test_seed)
