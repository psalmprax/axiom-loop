"""Blind search. The two-label selector is reported separately."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import json
import dsl
from bench_feedback import tasks
from axiom_loop.investigation.bridge import engine,propose
from axiom_loop.investigation.pool_selection import select


def trial(job):
    exe,d,mode,seed,offset,cases=job
    examples=[(x,[dsl.run(p,list(q)) for q in x]) for x,p,_ in cases]
    start=perf_counter()
    reports=propose(exe,examples,depth=d,width=384,budget=384*24*d+24000,mode=mode)
    elapsed=perf_counter()-start
    rows=[]
    for i,((xs,p,judge),(_,ys),r) in enumerate(zip(cases,examples,reports,strict=True)):
        def observe(q):
            if q in judge:raise ValueError('judge leakage')
            return dsl.run(p,list(q))
        picked=select(xs,ys,r['fits'],observe,seed=seed+offset+i)
        truth=[dsl.run(p,list(q)) for q in judge]
        def hits(a):
            return bool(a) and [dsl.run(a,list(q)) for q in judge]==truth
        rows.append(dict(first=int(hits(next(iter(r['fits']),None))),any=int(any(map(hits,r['fits']))),
                    selected=int(hits(picked['answer'])),queries=len(picked['labels']),
                    fits=len(r['fits']),steps=r['steps'],joins=r['joins']))
    return dict(depth=d,seed=seed,mode=mode,seconds=elapsed,rows=rows)


if __name__=='__main__':
    with engine() as exe, ProcessPoolExecutor(4) as pool:
        jobs=[]
        for d in (15,25):
            for seed in (75103,75104):
                cases=list(tasks(seed+d*100,[d]*32,69,holdout=True))
                for i in range(0,len(cases),8):
                    jobs.extend((exe,d,m,seed,i,cases[i:i+8]) for m in (3,4))
        print(json.dumps(list(pool.map(trial,jobs)),separators=(',',':')))
