"""Fresh experiment after the fixed bridge trial. Compare three ranking metrics."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import json
import dsl
from bench_feedback import tasks
from axiom_loop.investigation.bridge import engine, propose


def one(args):
    exe, depth, cases, mode = args
    rows=[(x,[dsl.run(p,list(q)) for q in x]) for x,p,_ in cases]
    start=perf_counter()
    reports=propose(exe,rows,depth=depth,width=512,budget=512*24*depth+24000,mode=mode)
    elapsed=perf_counter()-start
    results=[]
    for r,(_,p,judge) in zip(reports,cases,strict=True):
        hits=[all(dsl.run(a,list(q))==dsl.run(p,list(q)) for q in judge) for a in r['fits']]
        results.append(dict(steps=r['steps'],joins=r['joins'],fits=len(hits),
                            first=int(bool(hits) and hits[0]),any=int(any(hits))))
    return dict(depth=depth,mode=mode,seconds=elapsed,results=results)


if __name__=='__main__':
    with engine() as exe, ProcessPoolExecutor(5) as pool:
        jobs=[]
        for d in (5,25):
            cases=list(tasks(4129160+d,[d]*80,69,holdout=True))
            for i in range(0,len(cases),8):
                jobs.extend((exe,d,cases[i:i+8],m) for m in (0,1,2))
        reports=list(pool.map(one,jobs))
    print(json.dumps(reports,allow_nan=False,separators=(',',':')))
