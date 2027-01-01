"""Fresh width-five/six unplanted exact transfer against supported older routes."""
import argparse
import json
import random
from pathlib import Path
import compiler_backend as old
import compiler_r11 as r11

def main():
    a=argparse.ArgumentParser()
    for x in ('library','geo','out'):a.add_argument('--'+x,type=Path,required=True)
    a.add_argument('--seed',type=int,default=20270101479);a.add_argument('--cases',type=int,default=8)
    args=a.parse_args();rng=random.Random(args.seed);rows=[]
    for i in range(args.cases):
        n=5+i%2;alphabet=[g for g,v in old.ARITY.items() if v<=n]
        # Uniform supported mixed gates; no planted identities.
        length=8+rng.randrange(9)
        gates=tuple((g,*rng.sample(range(n),old.ARITY[g])) for g in [rng.choice(alphabet) for _ in range(length)])
        p=old.Program('wide',n,gates)
        r=r11.wide_structural(p,library=args.library,geo_driver=args.geo,budget=24)
        assert r['independent']['full_operator_equal'] and r['independent']['full_basis_columns']==1<<n
        assert all(r['selected'][k]<=r['prior'][k] for k in old.ORDER)
        rows.append({'case':i,'input':p.to_dict(),'result':r})
        print(i,n,r['promoted'],r['prior']['gates'],r['selected']['gates'],flush=True)
    total={k:{m:sum(x['result'][k][m] for x in rows) for m in old.ORDER} for k in ('raw','prior','selected')}
    report={'scope':'separate width5/6 transfer vs actual supported prior native/GTC/local GEO routes, no full R10 comparison',
            'seed':args.seed,'cases':len(rows),'promoted':sum(x['result']['promoted'] for x in rows),
            'full_columns':sum(x['result']['independent']['full_basis_columns'] for x in rows),'totals':total,'rows':rows}
    args.out.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print({k:v for k,v in report.items() if k!='rows'})
if __name__=='__main__':main()
