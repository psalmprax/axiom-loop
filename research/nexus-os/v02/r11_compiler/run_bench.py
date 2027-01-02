"""Fresh unplanted exact R10/R11 matched benchmark."""
import argparse
import json
import random
import time
from pathlib import Path
import compiler_backend as old
import compiler_r10 as r10
import compiler_r11 as r11
import structural


def main():
    a=argparse.ArgumentParser()
    for x in ('library','geo','native','out'):a.add_argument('--'+x,type=Path,required=True)
    a.add_argument('--seed',type=int,default=20270101461);a.add_argument('--cases',type=int,default=64)
    a.add_argument('--long',action='store_true');a.add_argument('--cold',action='store_true')
    args=a.parse_args();rng=random.Random(args.seed);rows=[]
    st=time.perf_counter()
    sessions={k:None if args.cold else r10.NativeSession(args.native) for k in ('r10','r11')}
    setup=time.perf_counter()-st
    try:
        for i in range(args.cases):
            n=(3+i%2) if args.long else (2+i%3)
            alphabet=[g for g,v in old.ARITY.items() if v<=n]
            length=(20+rng.randrange(21)) if args.long else (10+rng.randrange(23))
            gates=[(g,*rng.sample(range(n),old.ARITY[g])) for g in [rng.choice(alphabet) for _ in range(length)]]
            req=old.operation(n,gates,32);outputs={};times={}
            for arm in ('r10','r11') if i%2==0 else ('r11','r10'):
                old.commute.cache_clear();structural.local_forms.cache_clear()
                t=time.perf_counter()
                f=r10.optimize if arm=='r10' else r11.optimize
                o=f(req,library=args.library,geo_driver=args.geo,native_search=args.native,session=sessions[arm])
                times[arm]=time.perf_counter()-t
                if not o['verified']:raise RuntimeError(f'{i} {arm} refused: {o}')
                outputs[arm]=o
            prior,selected=outputs['r10'],outputs['r11']
            assert prior['exact_result']==selected['proof']['r10_fallback'],(i,prior['metrics'],selected['metrics'])
            assert prior['proof']['apedp_signed_unitary']==selected['proof']['r10_signed_proof']
            assert prior['metrics']['selected']==selected['metrics']['r10_fallback']
            p,_=old.parse(req);c=old.Program.from_dict(selected['exact_result'])
            assert old.exact_equivalence(p,c)['full_operator_equal']
            assert old.fullproof(p,c)==selected['proof']['apedp_signed_unitary']
            b=prior['metrics']['selected'];m=selected['metrics']['selected']
            assert all(m[k]<=b[k] for k in old.ORDER)
            assert (b!=m)==(selected['status']=='promoted')
            rows.append({'case':i,'request':req,'r10':prior,'r11':selected,'wall_s':times})
            if i%8==0:print(i,selected['status'],b['ccx'],m['ccx'],b['gates'],m['gates'],round(times['r10'],3),round(times['r11'],3),flush=True)
    finally:
        st=time.perf_counter()
        for x in sessions.values():
            if x is not None:x.close()
        shutdown=time.perf_counter()-st
    total={k:{m:sum(x[k]['metrics']['selected'][m] for x in rows) for m in old.ORDER} for k in ('r10','r11')}
    # Both reused processes initialized and shut down; split shared lifecycle
    # overhead equally, separately recorded (all actual per-op work measured).
    life=(setup+shutdown)/2
    data={'schema':'nexus.r11.compiler-benchmark.v1','seed':args.seed,'cases':len(rows),'unplanted':True,'long':args.long,'cold_session_per_request':args.cold,
          'promoted':sum(x['r11']['status']=='promoted' for x in rows),'exact_r10_fallback_matches':len(rows),'totals':total,
          'r10_wall_s':sum(x['wall_s']['r10'] for x in rows)+life,'r11_wall_s':sum(x['wall_s']['r11'] for x in rows)+life,
          'combined_process_lifecycle_s':setup+shutdown,
          'memo':{k:sum(x['r11']['metrics']['memo'][k] for x in rows) for k in ('proof_evals','proof_hits','metric_evals','metric_hits')},
          'additional_inspections':sum(x['r11']['metrics']['r11_inspections'] for x in rows),'rows':rows,
          'scope':'bounded signed exact width2..4 host compilation; no hardware execution'}
    args.out.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in data.items() if k!='rows'},indent=2))
if __name__=='__main__':main()
