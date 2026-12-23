"""Action-conditioned prediction with a real second observation and held-out length."""
import json
from time import perf_counter
import numpy as np
import dsl
from bench_predictive_queries import data
from axiom_loop.investigation.sequential_probe import context,partition,second,structural,deploy
from axiom_loop.investigation.requery import fit

def build(seed,length,n):
    d=data(seed,length,n)
    g=np.random.default_rng(seed+77)
    features=[]; targets=[]; utility=[]; episodes=[]
    for beam,queries in d['tasks']:
        def sig(p,q):
            v=dsl.run(p,list(q))
            return None if v is None else tuple(v)
        table=[[sig(p,q) for p in beam] for q in queries]
        judge=[tuple(map(int,g.integers(-9,10,size=int(g.integers(1,10))))) for _ in range(32)]
        truth=[tuple(sig(p,q) for q in judge) for p in beam]
        src=int(g.integers(8))
        y=[]; rewards=[]
        for j in range(len(queries)):
            groups=partition(table,j,range(8))
            finals=[v for u in groups for v in partition(table,second(table,j,u),u)]
            sizes=sorted(map(len,groups),reverse=True); sizes2=sorted(map(len,finals),reverse=True)
            y.append(np.array(sizes+[0]*(8-len(sizes))+sizes2+[0]*(8-len(sizes2)))/8)
            matches=next(v for v in finals if src in v)
            initial=next(v for v in groups if src in v)
            rewards.append(float(truth[matches[0]]==truth[src])-.35*len(initial)/8)
        features.append(context(beam,queries));targets.append(y);utility.append(rewards)
        episodes.append((beam,queries,src,truth,table))
    return np.asarray(features),np.asarray(targets),np.asarray(utility),episodes

def run():
    x,y,r,_=build(619832,3,640)
    tx,ty,_,test=build(919832,4,256)
    out={}
    for seed in (701,702,703):
        report={}
        for rep in ('raw','predictive','shuffled'):
            enc,weights,ledger=fit(x,y,r,seed,representation=rep,seconds=.20)
            arms={}
            for name,w in list(weights.items())+[(k,None) for k in ('exact','longest','diverse','fixed')]:
                passed=[];work=labels=0;start=perf_counter()
                for beam,qs,src,truth,table in test:
                    def observe(q):return table[qs.index(q)][src]
                    result=deploy(beam,qs,observe,predictor=enc if w is not None else None,weights=w,
                                  heuristic=name if name in ('longest','diverse','fixed') else None)
                    answer=result['answer']
                    passed.append(int(answer is not None and truth[beam.index(answer)]==truth[src]))
                    work+=result['executions'];labels+=len(result['actions'])
                arms[name]=dict(correct=sum(passed),per_task=passed,executions=work,labels=labels,
                                seconds=perf_counter()-start)
            stats=enc.predictor.stats(tx,ty) if enc.predictor is not None else None
            report[rep]=dict(arms=arms,ledger=ledger,predictor=stats)
        out[seed]=report
    return dict(train=640,test=256,judge_per_task=32,results=out)
if __name__=='__main__':print(json.dumps(run(),separators=(',',':'),allow_nan=False))
