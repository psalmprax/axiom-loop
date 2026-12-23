"""Fresh search comparison with same primitive-call bound."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import json
import dsl
from bench_feedback import tasks
from axiom_loop.investigation import bridge,splice

def one(args):
    exe, depth, cases, mode,seed=args
    rows=[(x,[dsl.run(p,list(q)) for q in x]) for x,p,_ in cases]
    start=perf_counter(); kw=dict(width=384,depth=depth,budget=384*24*depth+24000)
    reports=bridge.propose(exe,rows,**kw) if mode=='bridge' else splice.propose(exe,rows,seed=seed,**kw)
    result=[]
    for r,(_,p,judge) in zip(reports,cases,strict=True):
        hits=[all(dsl.run(a,list(q))==dsl.run(p,list(q)) for q in judge) for a in r['fits']]
        result.append(dict(first=int(bool(hits) and hits[0]),any=int(any(hits)),fits=len(hits),steps=r['steps']))
    return dict(depth=depth,mode=mode,seconds=perf_counter()-start,results=result)

if __name__=='__main__':
    with bridge.engine() as b,splice.engine() as s,ProcessPoolExecutor(4) as pool:
        jobs=[]
        for d in (5,15,25):
            cases=list(tasks(2951280+d,[d]*48,69,holdout=True))
            for i in range(0,len(cases),8):
                jobs.extend((exe,d,cases[i:i+8],kind,621+i) for exe,kind in ((b,'bridge'),(s,'splice')))
        output=list(pool.map(one,jobs))
    print(json.dumps(output,separators=(',',':')))
