"""Fresh unplanted R9 vs R10 matched benchmark, no metric leakage."""
import argparse
import json
import random
import time
from pathlib import Path
import compiler_backend as old
import compiler_r9 as r9
import compiler_r10 as r10

def main():
    a=argparse.ArgumentParser()
    for x in ('library','geo','r9-native','r10-native','out'):a.add_argument('--'+x,type=Path,required=True)
    a.add_argument('--seed',type=int,default=20270101431)
    a.add_argument('--cases',type=int,default=64)
    a.add_argument('--long',action='store_true')
    a.add_argument('--cold',action='store_true')
    args=a.parse_args();rng=random.Random(args.seed);rows=[]
    start=time.perf_counter();session=None if args.cold else r10.NativeSession(args.r10_native);setup=time.perf_counter()-start
    try:
        for i in range(args.cases):
            n=(3+i%2) if args.long else (2+i%3)
            alphabet=[g for g,v in old.ARITY.items() if v<=n]
            length=(20+rng.randrange(21)) if args.long else (10+rng.randrange(23))
            gates=[(g,*rng.sample(range(n),old.ARITY[g])) for g in [rng.choice(alphabet) for _ in range(length)]]
            req=old.operation(n,gates,32)
            outputs={};timings={}
            for arm in ('r9','r10') if i%2==0 else ('r10','r9'):
                old.commute.cache_clear()
                t=time.perf_counter()
                if arm=='r9':o=r9.optimize(req,library=args.library,geo_driver=args.geo,native_search=args.r9_native)
                else:o=r10.optimize(req,library=args.library,geo_driver=args.geo,native_search=args.r10_native,session=session)
                timings[arm]=time.perf_counter()-t
                if not o['verified']:raise RuntimeError(f'{i} {arm} refused: {o}')
                outputs[arm]=o
            prior,selected=outputs['r9'],outputs['r10']
            assert prior['exact_result']==selected['proof']['r9_fallback'],(i,prior['metrics'],selected['metrics'])
            assert prior['metrics']['selected']==selected['metrics']['r9_fallback']
            assert prior['proof']['apedp_signed_unitary']==selected['proof']['r9_signed_proof']
            p,_=old.parse(req);c=old.Program.from_dict(selected['exact_result'])
            assert old.exact_equivalence(p,c)['full_operator_equal']
            b=prior['metrics']['selected'];m=selected['metrics']['selected']
            assert all(m[k]<=b[k] for k in old.ORDER)
            assert (b!=m)==(selected['status']=='promoted')
            rows.append({'case':i,'request':req,'r9':prior,'r10':selected,'wall_s':timings})
            if i%8==0:print(i,selected['status'],b['ccx'],m['ccx'],b['gates'],m['gates'],round(timings['r9'],3),round(timings['r10'],3),flush=True)
    finally:
        end=time.perf_counter()
        if session is not None:session.close()
        shutdown=time.perf_counter()-end
    total={'r9':{m:sum(x['r9']['metrics']['selected'][m] for x in rows) for m in old.ORDER},
           'r10':{m:sum(x['r10']['metrics']['selected'][m] for x in rows) for m in old.ORDER}}
    metrics={'schema':'nexus.r10.compiler-benchmark.v1','seed':args.seed,'cases':len(rows),'unplanted':True,'long':args.long,'cold_session_per_request':args.cold,
             'promoted':sum(x['r10']['status']=='promoted' for x in rows),'r9_exact_fallback_matches':len(rows),
             'totals':total,'r9_wall_s':sum(x['wall_s']['r9'] for x in rows),'r10_wall_s':sum(x['wall_s']['r10'] for x in rows)+setup+shutdown,
             'r10_session_setup_shutdown_s':setup+shutdown,
             'cache':{k:sum(x['r10']['metrics']['native_cache'][k] for x in rows) for k in ('queries','hits','builds','query_s')},
             'r10_additional_inspections':sum(x['r10']['metrics']['r10_inspections'] for x in rows),
             'scope':'bounded signed exact width2..4 host compilation; no hardware execution','rows':rows}
    args.out.write_text(json.dumps(metrics,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in metrics.items() if k!='rows'},indent=2))
if __name__=='__main__':main()
