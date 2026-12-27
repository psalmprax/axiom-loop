"""Fresh exploratory CPU-budget comparison; no source-code self-rewriting."""
import argparse,json,random,time
from pathlib import Path
from apedp_dyn.omega_r11_certificate import verify_chain
from scientia_x.omega_r11_discovery import chain_search,binary_chain

def main(out):
    rng=random.Random(38491);panel=list(range(240,513));rng.shuffle(panel);rows=[]
    budget=6_000_000
    for i,n in enumerate(panel[:72]):
        for repeat in range(3):
            r={'exponent':n,'repeat':repeat,'binary':len(binary_chain(n))}
            for arm in ['star','adaptive'][::(-1 if (i+repeat)%2 else 1)]:
                t=time.process_time_ns();a=chain_search(n,100000,seed=n*3917+repeat,policy=arm,initial='star',cpu_budget_ns=budget);cost=time.process_time_ns()-t
                r[arm]={**a,'multiplications':verify_chain(n,a['steps'])['multiplications'],'cpu_ns':cost}
            rows.append(r)
    out.write_text(json.dumps({'scope':'exploratory process-CPU-time budget; one attempted pair and bookkeeping may overshoot; not independently blind','per_task_cpu_ns':budget,'fixed_arm_from_prior_training':'star','rows':rows},separators=(',',':'))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();main(a.out)
