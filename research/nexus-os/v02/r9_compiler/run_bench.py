"""Fresh unplanted broad mixed quantum circuit panel; exact target controls."""
import argparse
import json
import random
from pathlib import Path
import compiler_r9 as r
import compiler_backend as old


def main():
    ap=argparse.ArgumentParser()
    for name in ('library','geo','native','out'):ap.add_argument('--'+name,required=True,type=Path)
    ap.add_argument('--seed',type=int,default=20270101409)
    ap.add_argument('--cases',type=int,default=64)
    args=ap.parse_args()
    rng=random.Random(args.seed)
    rows=[]
    for i in range(args.cases):
        # Predeclare width/length distributions and uniform gates, no
        # cancellation injection or post-hoc rejection of hard circuits.
        n=2+i%3
        alphabet=[g for g,v in old.ARITY.items() if v<=n]
        length=10+rng.randrange(23)
        gates=[(g,*rng.sample(range(n),old.ARITY[g])) for g in [rng.choice(alphabet) for _ in range(length)]]
        req=old.operation(n,gates,32)
        row=r.optimize(req,library=args.library,geo_driver=args.geo,native_search=args.native)
        if not row['verified']:
            raise RuntimeError(f'panel {i} refused: {row}')
        selected=old.Program.from_dict(row['exact_result'])
        a,b,c=(row['metrics'][k] for k in ('raw','strongest_v8_incumbent','selected'))
        assert all(c[k]<=b[k]<=a[k] for k in old.ORDER)
        # Exact capability declaration supports chosen gates, full wire map.
        target=r.target(n,[list(g) for g in sorted(set(selected.gates))],len(selected.gates),c['logical_depth'])
        admission=r.admit_target(req,row['exact_result'],target)
        assert admission['verified']
        rows.append({'case':i,'request':req,'result':row,'target':target,'target_admission':admission})
        if i%8==0:print(i,row['status'],b['ccx'],c['ccx'],b['gates'],c['gates'],flush=True)
    total={k:{m:sum(x['result']['metrics'][k][m] for x in rows) for m in old.ORDER} for k in ('raw','strongest_v8_incumbent','selected')}
    hostile=[]
    # Fresh direct semantic negative: X Z X differs by global phase from Z.
    req=old.operation(1,[('X',0),('Z',0),('X',0)],8)
    false=old.Program('scientific',1,(('Z',0),)).to_dict()
    goodcap=r.target(1,[['Z',0]],1,1)
    assert not r.admit_target(req,false,goodcap)['verified'];hostile.append('global-phase counterexample')
    req=old.operation(3,[('CCX',0,1,2)],8);original,_=old.parse(req)
    for name,cap in [
        ('unsupported gate',r.target(3,[['CX',0,2]],1,1)),
        ('reversed placement',r.target(3,[['CCX',0,2,1]],1,1)),
        ('gate cap',r.target(3,[['CCX',0,1,2]],0,1)),
        ('depth cap',r.target(3,[['CCX',0,1,2]],1,0)),
        ('width cap',r.target(2,[['CX',0,1]],4,4)),
    ]:
        assert not r.admit_target(req,original.to_dict(),cap)['verified'];hostile.append(name)
    bad=r.target(3,[['CCX',0,1,2]],1,1);bad['target_sha256']='bad'
    assert not r.admit_target(req,original.to_dict(),bad)['verified'];hostile.append('target identity')
    payload={'schema':'nexus.r9.compiler-benchmark.v1','seed':args.seed,'cases':len(rows),'unplanted':True,
             'scope':'fresh bounded width2..4 mixed gates, exact signed full operator; no physical execution',
             'promoted':sum(x['result']['status']=='promoted' for x in rows),'totals':total,
             'prior_wall_s':sum(x['result']['metrics']['prior_wall_s'] for x in rows),
             'total_wall_s':sum(x['result']['metrics']['total_wall_s'] for x in rows),
             'target_admitted':len(rows),'target_hostile_refused':hostile,'rows':rows}
    args.out.write_text(json.dumps(payload,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in payload.items() if k!='rows'},indent=2))
if __name__=='__main__':main()
