"""Two-stage acquisition on a bounded candidate pool, with a predictive first action.

The second action is selected from actual surviving hypotheses. No private
judge or source program enters deployment. Results remain sample-consistent.
"""
from collections import Counter
import numpy as np
from .predictive_queries import describe
from ..research.verify import execute


def output(p,q):
    y=execute(p,q)
    return None if y is None else tuple(y)


def context(programs,queries):
    # Shared context probes are not target labels. The candidate programs
    # are public hypotheses, and every cheap execution is counted.
    basic=describe(programs,queries)
    anchors=((-2,-1,0,1,2),(3,1,3,-2,0),(-3,-3,-1,2,4,0,1))
    features=[]
    for q in anchors:
        outs=[output(p,q) for p in programs]
        valid=[x for x in outs if x is not None]
        features.extend([len(Counter(outs))/8,len(valid)/8,
                         sum(map(len,valid))/72,
                         max(Counter(outs).values())/8])
    return np.column_stack((basic,np.repeat([features],len(queries),axis=0)))


def partition(table,j,live):
    groups={}
    for i in live: groups.setdefault(table[j][i],[]).append(i)
    return list(groups.values())


def second(table,first,live):
    return min((j for j in range(len(table)) if j!=first),
           key=lambda j:(max(map(len,partition(table,j,live))),
                         sum(len(s)**2 for s in partition(table,j,live)),j))


def structural(table):
    def rank(j):
        final=[s for g in partition(table,j,range(8)) for s in partition(table,second(table,j,g),g)]
        return max(map(len,final)),sum(len(s)**2 for s in final),j
    return min(range(len(table)),key=rank)


def deploy(programs,queries,observe,*,predictor=None,weights=None,heuristic=None,planning="legacy"):
    if (len(programs)!=8 or not 2<=len(queries)<=128 or len(set(map(tuple,queries)))!=len(queries)
        or any(not 1<=len(q)<=9 or any(type(v) is not int or abs(v)>10 for v in q) for q in queries)
        or not callable(observe)):
        raise ValueError('eight hypotheses and distinct probes required')
    if planning not in ('legacy','lazy','bounded','incremental'):raise ValueError('invalid planner')
    if (predictor is None)!=(weights is None):raise ValueError('incomplete policy')
    if heuristic not in (None,'longest','diverse','fixed') or (predictor is not None and heuristic is not None):
        raise ValueError('invalid heuristic')
    if any(not 1<=len(p)<=5 or any(type(i) is not int or not 0<=i<24 for i in p) for p in programs):
        raise ValueError('invalid program')
    if planning != 'legacy':
        from .verified_probe_plan import CachedPlan
        plan=CachedPlan(programs,queries,bound=planning in ('bounded','incremental'),incremental=planning=='incremental')
        work=0
        if predictor is None and heuristic is None:
            first=plan.first()
        elif heuristic is not None:
            first=0 if heuristic=='fixed' else max(range(len(queries)),
                key=lambda j:(len(queries[j]),len(set(queries[j]))) if heuristic=='longest'
                else (len(set(queries[j])),len(queries[j])))
        else:
            z=np.tanh(predictor.encode(context(programs,queries)))
            scores=z@weights
            if not np.isfinite(scores).all():raise ValueError('invalid weights')
            first=int(scores.argmax());work=24
        first_values=[plan.value(first,i) for i in range(8)]
        value=observe(queries[first]);value=None if value is None else tuple(value)
        live=[i for i in range(8) if first_values[i]==value]
        if not live:
            return dict(answer=None,actions=[first],executions=work+plan.executions,status='out_of_pool')
        j,_=plan.second(first,live)
        second_values={i:plan.value(j,i) for i in live}
        value=observe(queries[j]);value=None if value is None else tuple(value)
        live=[i for i in live if second_values[i]==value]
        return dict(answer=programs[live[0]] if live else None,actions=[first,j],
                    executions=work+plan.executions,
                    status='sample_consistent' if live else 'out_of_pool',survivors=len(live))
    if predictor is None and heuristic is None:
        table=[[output(p,q) for p in programs] for q in queries]
        first=structural(table);work=8*len(queries)
    else:
        if heuristic is not None:
            first=0 if heuristic=='fixed' else max(range(len(queries)),
                key=lambda j:(len(queries[j]),len(set(queries[j]))) if heuristic=='longest'
                else (len(set(queries[j])),len(queries[j])))
            work=0
        else:
            z=np.tanh(predictor.encode(context(programs,queries)))
            scores=z@weights
            if not np.isfinite(scores).all():raise ValueError('invalid weights')
            first=int(scores.argmax());work=24
        table=[[None]*8 for _ in queries]
        table[first]=[output(p,queries[first]) for p in programs];work+=8
    value=observe(queries[first]);value=None if value is None else tuple(value)
    live=[i for i in range(8) if table[first][i]==value]
    if not live:
        return dict(answer=None,actions=[first],executions=work,status='out_of_pool')
    if predictor is not None or heuristic is not None:
        for j,q in enumerate(queries):
            if j!=first:
                for i in live:table[j][i]=output(programs[i],q)
                work+=len(live)
    j=second(table,first,live)
    value=observe(queries[j]);value=None if value is None else tuple(value)
    live=[i for i in live if table[j][i]==value]
    return dict(answer=programs[live[0]] if live else None,actions=[first,j],executions=work,
                status='sample_consistent' if live else 'out_of_pool',survivors=len(live))
