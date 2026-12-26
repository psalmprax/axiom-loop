"""Held-out exact completions on real extracted DQI tensor models."""
import argparse, json, random
from collections import Counter
from scientia_x.omega_partial_field import complete, complete_symmetry
from apedp_dyn.omega_partial_field_certificate import verify_completion
def run(models,seed=9026):
    rng=random.Random(seed)
    selected=[]
    for degree in (12,24):
        pool=[m['model']['tensor'] for m in models if m['model']['degree']==degree]
        selected+=rng.sample(pool,min(12,len(pool)))
    result={}
    for rate in (0.0,0.05,0.10,0.20):
        for errors in (0,1,2):
            c=Counter()
            for index,T in enumerate(selected):
                n=len(T);o=[r[:] for r in T]
                cells=rng.sample([(i,j) for i in range(n) for j in range(n)],round(rate*n*n)+errors)
                for i,j in cells[:round(rate*n*n)]:o[i][j]=None
                for i,j in cells[round(rate*n*n):]:o[i][j]^=1<<rng.randrange(n)
                for budget in (1,16,"sym16"):
                    rec=complete_symmetry(o,attempts=16,seed=seed+index) if budget=="sym16" else complete(o,attempts=budget,max_edits=1,seed=seed+index)
                    prefix=str(budget)
                    c[prefix+'_cases']+=1
                    if rec['status']=='CANDIDATE_COMPLETION':
                        cert=verify_completion(o,rec,1)
                        exact=cert['tensor']==T
                        c[prefix+'_correct' if exact else prefix+'_wrong']+=1
                        if errors>1:c[prefix+'_overbudget_accepted']+=1
                        c[prefix+'_basis_pairs']+=cert['basis_pairs']
                    else:c[prefix+'_abstained']+=1
            result[f'{int(rate*100)}pct_{errors}faults']=dict(c)
    return {'models':len(selected),'seed':seed,'conditions':result}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('models');p.add_argument('out');a=p.parse_args()
    with open(a.models) as f:m=json.load(f)
    with open(a.out,'w') as f:json.dump(run(m),f,indent=2)
