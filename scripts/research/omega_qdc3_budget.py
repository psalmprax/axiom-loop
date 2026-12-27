"""Exploratory equal process-CPU-time policy improvement experiment.
Train on disjoint generated cases, freeze learned policy, evaluate against the
strongest fixed policy chosen from training. POSIX process CPU timer includes
proposal + certificate + selection work; disclose measured overshoot. This
is policy learning, not autonomous source-code RSI.
"""
import argparse,json,random,signal,time,statistics
from pathlib import Path
from scientia_x.omega_qdc_scalable import reed_muller_reduce,xor_space,rank
from axiom_gtc.omega_qdc_scalable import lower,direct
from apedp_dyn.omega_qdc_scalable import verify_linear,resources

POLICIES=('coordinate','active','hybrid')

def cases(seed,count):
    rng=random.Random(seed);out=[]
    for i in range(count):
        n=6+i%3;family=i%3
        if family==0:base=rng.sample([1<<j for j in range(n)],4)
        elif family==1:
            while True:
                base=rng.sample(range(1,1<<n),4)
                if rank(base)==4:break
        else:base=rng.sample([1<<j for j in range(n)],4)
        space=xor_space(base)[1:];terms={m:rng.choice((1,3,5,7)) for m in rng.sample(space,rng.randrange(9,16))}
        for _ in range(3+i%5):terms[rng.randrange(1,1<<n)]=rng.choice((1,2,3,4,5,6,7))
        if family==2:
            for k in rng.sample(range(1,1<<n),4):terms[k]=1
        p={'schema':'axiom.qdc.scalable/v1','mode':'affine_phase','qubits':n,'rows':[1<<j for j in range(n)],'offset':0,'phases':[[m,k] for m,k in terms.items()],'global_phase':0}
        # Observable feature; does not reveal the generator's latent family label.
        density=sum(m.bit_count() for m in terms)/len(terms);context='sparse' if density<2.8 else 'dense'
        out.append((p,context,terms))
    return out

def run_arm(case,policy_order,budget_ns,seed,attempt_limit=None):
    p,context,terms=case;n=p['qubits'];rows=p['rows'];off=[0]*n
    g=direct(n,rows,off,terms);verify_linear(p,g);baseline=resources(n,g);best=(baseline['t'],baseline['cx'],baseline['gates']);bestg=g;trials=0;by={k:[] for k in POLICIES}
    def timeout(*_):raise TimeoutError('process CPU budget')
    old=signal.signal(signal.SIGPROF,timeout);start=time.process_time_ns();signal.setitimer(signal.ITIMER_PROF,budget_ns/1e9 if attempt_limit is None else 0)
    try:
        while attempt_limit is None or trials<attempt_limit:
            if attempt_limit is None and time.process_time_ns()-start>=budget_ns:break
            pol=policy_order[trials%len(policy_order)];tt,_=reed_muller_reduce(terms,n,policy=pol,seed=(seed+trials*7919)%2**32,steps=24)
            c=lower(n,rows,off,tt,0,policy='greedy',elimination='sparse');verify_linear(p,c);v=resources(n,c);key=(v['t'],v['cx'],v['gates'])
            if attempt_limit is None and time.process_time_ns()-start>=budget_ns:break
            by[pol].append(baseline['t']-v['t'])
            if key<best:best=key;bestg=c
            trials+=1
    except TimeoutError:pass
    finally:signal.setitimer(signal.ITIMER_PROF,0);elapsed=time.process_time_ns()-start;signal.signal(signal.SIGPROF,old)
    # Recheck completed winner outside the timed interval, equally for all arms.
    cert=verify_linear(p,bestg)
    return {'baseline':baseline,'selected':resources(n,bestg),'gates':bestg,'certificate':cert,'trials':trials,'cpu_ns':elapsed,'by_policy':by,'context':context,'policy_order':list(policy_order)}

def study(budget_ms=25):
    budget=int(budget_ms*1e6);train=cases(813134,18);test=cases(932107,24);scores={c:{p:[] for p in POLICIES} for c in ('sparse','dense')};training=[]
    for i,case in enumerate(train):
        arms={p:run_arm(case,[p],budget,i*13) for p in POLICIES}
        for p,a in arms.items():scores[case[1]][p].append(a['baseline']['t']-a['selected']['t'])
        training.append({'case':i,'problem':case[0],'arms':arms})
    global_score={p:statistics.mean(scores['sparse'][p]+scores['dense'][p]) for p in POLICIES};fixed=max(POLICIES,key=lambda p:(global_score[p],p));learned={c:sorted(POLICIES,key=lambda p:(-statistics.mean(scores[c][p]) if scores[c][p] else -global_score[p],p)) for c in scores}
    rows=[];rng=random.Random(6003)
    for i,case in enumerate(test):
        # Frozen context policy emphasizes the best learned arm while retaining diversity.
        rank=learned[case[1]];adaptive=[rank[0],rank[0],rank[1],rank[0],rank[2]];arm_order=['fixed','adaptive'];rng.shuffle(arm_order);arms={}
        for label in arm_order:arms[label]=run_arm(case,[fixed] if label=='fixed' else adaptive,budget,20261227+i*997)
        rows.append({'case':i,'problem':case[0],'arms':arms});print(i,'T',arms['fixed']['selected']['t'],arms['adaptive']['selected']['t'],'cpu ms',round(arms['fixed']['cpu_ns']/1e6,2),round(arms['adaptive']['cpu_ns']/1e6,2),flush=True)
    summary={'budget_ms':budget_ms,'training_cases':len(train),'evaluation_cases':len(test),'fixed_policy':fixed,'learned_order':learned,'training_cpu_ns':sum(a['cpu_ns'] for r in training for a in r['arms'].values()),'arms':{}}
    for arm in ('fixed','adaptive'):
        ar=[r['arms'][arm] for r in rows];summary['arms'][arm]={'t':sum(a['selected']['t'] for a in ar),'cx':sum(a['selected']['cx'] for a in ar),'gates':sum(a['selected']['gates'] for a in ar),'cpu_ns':sum(a['cpu_ns'] for a in ar),'completed_trials':sum(a['trials'] for a in ar),'max_overrun_ns':max(a['cpu_ns']-budget for a in ar),'no_trial':sum(not a['trials'] for a in ar)}
    summary['t_wins']=sum(r['arms']['adaptive']['selected']['t']<r['arms']['fixed']['selected']['t'] for r in rows);summary['t_losses']=sum(r['arms']['adaptive']['selected']['t']>r['arms']['fixed']['selected']['t'] for r in rows);summary['t_ties']=len(rows)-summary['t_wins']-summary['t_losses']
    counted=[]
    for i,case in enumerate(test):
        rank=learned[case[1]];aa={}
        for label,order in [('fixed',[fixed]),('adaptive',[rank[0],rank[0],rank[1],rank[0],rank[2]])]:aa[label]=run_arm(case,order,budget,20261227+i*997,attempt_limit=8)
        counted.append({'case':i,'arms':aa})
    summary['equal_attempt_control']={k:{'t':sum(r['arms'][k]['selected']['t'] for r in counted),'cx':sum(r['arms'][k]['selected']['cx'] for r in counted),'attempts':sum(r['arms'][k]['trials'] for r in counted),'cpu_ns':sum(r['arms'][k]['cpu_ns'] for r in counted)} for k in ('fixed','adaptive')}
    return {'summary':summary,'training':training,'evaluation':rows,'equal_attempt_control':counted}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--budget-ms',type=float,default=25);a=p.parse_args();r=study(a.budget_ms);a.out.write_text(json.dumps(r,separators=(',',':'))+'\n');print(json.dumps(r['summary'],indent=2))
