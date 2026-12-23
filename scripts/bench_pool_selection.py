from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import json
import dsl
from bench_feedback import tasks
from axiom_loop.investigation import bridge,splice
from axiom_loop.investigation.pool_selection import select

def one(args):
    be,se,depth,cases,seed=args
    rows=[(x,[dsl.run(p,list(q)) for q in x]) for x,p,_ in cases]
    start=perf_counter(); kw=dict(width=384,depth=depth,budget=384*24*depth+24000)
    br=bridge.propose(be,rows,**kw);sp=splice.propose(se,rows,seed=seed,**kw)
    result=[]
    for i,((x,p,judge),(_,y),b,s) in enumerate(zip(cases,rows,br,sp,strict=True)):
        arm={}
        for name,candidates in [('bridge',b['fits']),('splice',s['fits']),('union',b['fits']+s['fits'])]:
            def observe(q):
                if q in judge:raise ValueError('judge leakage')
                return dsl.run(p,list(q))
            def correct(a):
                return bool(a) and all(dsl.run(a,list(q))==dsl.run(p,list(q)) for q in judge)
            r=select(x,y,candidates,observe,seed=seed+i)
            arm[name]=dict(first=int(bool(candidates) and correct(candidates[0])),
                any=int(any(map(correct,candidates))),selected=int(correct(r['answer'])),
                labels=len(r['labels']),evaluations=r['evaluations'])
        result.append(arm)
    return dict(depth=depth,seconds=perf_counter()-start,results=result)
if __name__=='__main__':
    with bridge.engine() as b,splice.engine() as s,ProcessPoolExecutor(4) as pool:
        jobs=[]
        for d in (5,15,25):
            cases=list(tasks(2951280+d,[d]*48,69,holdout=True))
            for i in range(0,len(cases),8):jobs.append((b,s,d,cases[i:i+8],621+i))
        output=list(pool.map(one,jobs))
    print(json.dumps(output,separators=(',',':')))
