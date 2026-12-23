"""Counterexample-directed selection when candidate generation is incomplete."""
from .sequential_probe import output
from .requery import menu

def select(xs,ys,programs,observe,*,seed=28):
    if len(xs)!=5 or len(ys)!=5 or not callable(observe):raise ValueError('five public rows and oracle required')
    words=list(dict.fromkeys(map(tuple,programs)))
    if len(words)>128 or any(not 1<=len(p)<=25 or any(type(t) is not int or not 0<=t<24 for t in p)
        or any(output(p,x)!=tuple(y) for x,y in zip(xs,ys)) for p in words):
        raise ValueError('invalid proposal pool')
    queries=list(dict.fromkeys(q for group in menu(seed,exclude=xs) for q in group))
    live=words; log=[]; evaluations=0
    for _ in range(2):
        if not live:break
        predictions=[]
        for q in queries:
            if q in [p for p,_ in log]:continue
            out=[output(p,q) for p in live]
            groups={}
            for i,v in enumerate(out):groups.setdefault(v,[]).append(i)
            evaluations+=len(out)
            predictions.append((max(map(len,groups.values())),sum(len(v)**2 for v in groups.values()),q,groups))
        _,_,q,groups=min(predictions,key=lambda a:a[:3])
        val=observe(q);val=None if val is None else tuple(val)
        log.append((q,val))
        live=[live[i] for i in groups.get(val,[])]
    answer=min(live,key=lambda p:(len(p),p)) if live else None
    if answer is not None and any(output(answer,q)!=v for q,v in log):
        raise ArithmeticError('inconsistent selection')
    return dict(answer=answer,labels=log,evaluations=evaluations,survivors=len(live),
                status='sample_consistent' if live else 'unresolved')
