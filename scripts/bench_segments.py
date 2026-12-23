"""Separate black-box and instrumented identification on the same held-out generators."""
import json
from time import perf_counter
import random
import dsl
from bench_feedback import tasks
from axiom_loop.investigation import bridge,segments


def snapshots(inputs,source,spans):
    rows=[list(q) for q in inputs]
    panels=[rows]
    start=0
    for span in spans:
        rows=[dsl.run(source[start:start+span],q) for q in rows]
        if None in rows:
            raise ArithmeticError('undefined public trace')
        panels.append(rows)
        start+=span
    return panels


def run():
    report={}
    with bridge.engine() as base,segments.engine() as exe:
        for depth in (15,25):
            for seed in (75103,75104):
                cases=list(tasks(seed+depth*100,[depth]*32,69,holdout=True))
                start=perf_counter()
                initial=bridge.propose(base,[(x,[dsl.run(p,list(q)) for q in x]) for x,p,_ in cases],
                                       depth=depth,width=384,budget=384*24*depth+24000,mode=3)
                blind_s=perf_counter()-start
                rows=[]
                rng=random.Random(seed+9483)
                for (xs,src,judge),b in zip(cases,initial,strict=True):
                    truth=[dsl.run(src,list(q)) for q in judge]
                    def correct(a):
                        return int(bool(a) and [dsl.run(a,list(q)) for q in judge]==truth)
                    xs=list(xs)
                    # Only finite, fresh public traces. Count discarded attempts.
                    attempted=0
                    while len(xs)<24 and attempted<2000:
                        q=tuple(rng.randint(-9,9) for _ in range(rng.randint(6,9)))
                        attempted+=1
                        if q not in xs and q not in judge and dsl.run(src,list(q)) is not None:
                            xs.append(q)
                    if len(xs)!=24:raise ValueError('too few finite traces')
                    r=dict(extra_requests=attempted,blind=correct(next(iter(b['fits']),None)),
                           blind_any=int(any(map(correct,b['fits']))),blind_steps=b['steps'])
                    for width,n in ((3,5),(3,24),(4,24)):
                        spans=[min(width,depth-i) for i in range(0,depth,width)]
                        visible=snapshots(xs[:n],src,spans)
                        t=perf_counter()
                        y=segments.reconstruct(exe,visible,spans)
                        duration=perf_counter()-t
                        r[f'span{width}_rows{n}']=dict(hit=correct(y['answer']),steps=y['steps'],
                                seconds=duration,intermediate=y['intermediate_labels'],final=n)
                    rows.append(r)
                report[f'{depth}_{seed}']=dict(blind_s=blind_s,rows=rows)
    return report
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))
