"""Exploratory total CPU budget including adaptive training and verification.
Fixed heuristic gets the same total process CPU allowance and no training cost.
All tasks initially receive certified direct baseline; no late result accepted.
Timing is measured, not claimed bit-identical; no policy promoted automatically.
"""
import argparse,json,signal,time,random
from pathlib import Path
from omega_qdc4_panels import make_cases
from apedp_dyn.omega_qdc_symbolic import normalize,verify_symbolic
from axiom_gtc.omega_qdc_symbolic import lower_symbolic
from scientia_x.omega_qdc_symbolic import factors

def candidate(p,policy,cap,seed):
    fs=[] if policy=='direct' else factors(p['outputs'],p['phase'],policy,seed,cap)
    w,g=lower_symbolic(p,fs);c=verify_symbolic(p,w,g)
    return {'factors':fs,'gates':g,'width':w,'certificate':c}
def cost(c):return tuple(c['certificate'][k] for k in ('ccx','ccz','gates','width'))
def study_one(budget_ms=1200,seed=0):
    train=[(f,normalize(p)) for f,p in make_cases(542211+seed,12)];test=[(f,normalize(p)) for f,p in make_cases(990017+seed,24)]
    def arm(policy):
        adaptive=policy=='adaptive'
        start=time.process_time_ns();end=start+int(budget_ms*1e6);train_end=start+int(budget_ms*1e6*.25);train_rows=[];rows=[];trial=0
        # Always include cost of the same direct baselines inside both arms.
        for f,p in test:
            c=candidate(p,'direct',0,0);rows.append({'family':f,'problem':p,'baseline':c['certificate'],'selected':c})
        baseline_ns=time.process_time_ns()-start
        scores={f:{p:[] for p in ('greedy','largest','random')} for f,_ in train}
        if adaptive:
            for i,(f,p) in enumerate(train):
                if time.process_time_ns()>=train_end:break
                base=candidate(p,'direct',0,i)
                for pol in scores[f]:
                    if time.process_time_ns()>=train_end:break
                    c=candidate(p,pol,4,i)
                    if time.process_time_ns()>=train_end:break
                    gain=base['certificate']['ccx']-c['certificate']['ccx'];scores[f][pol].append(gain);train_rows.append({'family':f,'problem':p,'policy':pol,'selected':c,'gain':gain})
        trained=time.process_time_ns()-start-baseline_ns
        order={f:sorted(ps,key=lambda p:(-sum(ps[p])/len(ps[p]) if ps[p] else 0,p)) for f,ps in scores.items()}
        def timeout(*_):raise TimeoutError('total process CPU')
        old=signal.signal(signal.SIGPROF,timeout);remaining=max(0,end-time.process_time_ns())
        signal.setitimer(signal.ITIMER_PROF,remaining/1e9 if remaining else 0)
        try:
            while time.process_time_ns()<end:
                j=trial%len(rows);r=rows[j];step=trial//len(rows);f=r['family']
                pol=(order[f][step%3] if adaptive else ('greedy','largest','random')[step%3] if policy=='uniform' else policy);cap=(2,4,8,12)[step%4]
                c=candidate(r['problem'],pol,cap,step*17+j)
                if time.process_time_ns()>=end:break
                if cost(c)<cost(r['selected']):r['selected']=c
                trial+=1
        except TimeoutError:pass
        finally:signal.setitimer(signal.ITIMER_PROF,0);signal.signal(signal.SIGPROF,old)
        elapsed=time.process_time_ns()-start
        replay_start=time.process_time_ns()
        for r in rows:
            c=r['selected']
            if verify_symbolic(r['problem'],c['width'],c['gates'])!=c['certificate']:raise ValueError('replay')
        return {'total_cpu_ns':elapsed,'replay_cpu_ns':time.process_time_ns()-replay_start,'baseline_cpu_ns':baseline_ns,'training_cpu_ns':trained,'search_cpu_ns':elapsed-baseline_ns-trained,'budget_overrun_ns':max(0,elapsed-int(budget_ms*1e6)),'trials':trial,'training':train_rows,'rows':rows,'ccx':sum(r['selected']['certificate']['ccx'] for r in rows),'ccz':sum(r['selected']['certificate']['ccz'] for r in rows),'gates':sum(r['selected']['certificate']['gates'] for r in rows)}
    arms={};policies=['greedy','largest','random','uniform','adaptive'];random.Random(seed).shuffle(policies)
    for policy in policies:arms[policy]=arm(policy)
    fixed_policy=min((k for k in arms if k!='adaptive'),key=lambda k:(arms[k]['ccx'],arms[k]['ccz'],arms[k]['gates']))
    fixed=arms[fixed_policy];adaptive=arms['adaptive']
    outcomes=[(cost(a['selected'])>cost(b['selected']))-(cost(a['selected'])<cost(b['selected'])) for a,b in zip(fixed['rows'],adaptive['rows'])]
    return {'seed':seed,'budget_ms':budget_ms,'arms':arms,'strongest_fixed':fixed_policy,'adaptive_wins':outcomes.count(1),'adaptive_losses':outcomes.count(-1),'ties':outcomes.count(0),'training_cases':len(train),'evaluation_cases':len(test)}
def study(budget_ms=1200):
    rows=[study_one(budget_ms,s) for s in (0,917,2281)]
    totals={k:{m:sum(r['arms'][k][m] for r in rows) for m in ('total_cpu_ns','training_cpu_ns','replay_cpu_ns','trials','ccx','ccz','gates')} for k in rows[0]['arms']}
    best=min((k for k in totals if k!='adaptive'),key=lambda k:(totals[k]['ccx'],totals[k]['ccz'],totals[k]['gates']))
    return {'budget_ms':budget_ms,'rows':rows,'totals':totals,'strongest_fixed_aggregate':best,'adaptive_wins_vs_per_seed_best':sum(r['adaptive_wins'] for r in rows),'adaptive_losses_vs_per_seed_best':sum(r['adaptive_losses'] for r in rows),'ties_vs_per_seed_best':sum(r['ties'] for r in rows)}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--budget-ms',type=float,default=1200);a=p.parse_args();d=study(a.budget_ms);a.out.write_text(json.dumps(d,separators=(',',':'))+'\n');print({k:v for k,v in d.items() if k!='rows'})
