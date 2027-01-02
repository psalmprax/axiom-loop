"""Exact population propagation for timed, computational-basis CX circuits."""
from functools import lru_cache
from math import exp, isfinite
import numpy as np


def validate(params):
    if not 2 <= len(params) <= 10:
        raise ValueError('width')
    for t,p,q in params:
        if (any(type(x) not in (int,float) or not isfinite(x) for x in (t,p,q))
                or t<=0 or not 0<=p<=1 or not 0<=q<=1):
            raise ValueError('qubit calibration')


def schedule(n,gates,cal,late=False,local_io=False):
    """Idle intervals in ns. Local I/O skips waits before first and after last use."""
    end = [0.]*n
    timeline = []
    for a,b in (gates[::-1] if late else gates):
        start = max(end[a],end[b])
        stop = start+cal[a,b][1]
        timeline.append((start,stop,a,b))
        end[a]=end[b]=stop
    span = max(end)
    if late:
        timeline = [(span-y,span-x,a,b) for x,y,a,b in reversed(timeline)]
    events = []
    end = [0.]*n
    used = set()
    for start,stop,a,b in timeline:
        for i in (a,b):
            wait = start-end[i]
            if wait < -1e-7:
                raise ArithmeticError('overlap')
            if wait>1e-7 and (not local_io or i in used):
                events.append(('idle',i,wait))
            used.add(i)
            end[i] = stop
        events.append(('cx',a,b))
    for i,finish in enumerate(end):
        if span-finish>1e-7 and not local_io:
            events.append(('idle',i,span-finish))
    return events,span


@lru_cache(maxsize=32)
def indices(n):
    x = np.arange(1<<n)
    return x,[(x[x&1<<i==0],x[x&1<<i!=0]) for i in range(n)]


def failure_batch(params,cal,entry,words,late=False,local_io=False):
    validate(params)
    n = len(params)
    layout,gates = entry
    if sorted(layout)!=list(range(n)) or not len(words) or any(not 0<=w<1<<n for w in words):
        raise ValueError('input')
    x,pairs = indices(n)
    ideal = np.array([sum(((w>>i)&1)<<j for i,j in enumerate(layout)) for w in words])
    p = (x[:,None]==ideal).astype(float)
    events,_ = schedule(n,gates,cal,late,local_io)
    for op,a,b in events:
        if op=='idle':
            low,high = pairs[a]
            decay = p[high]*(1-exp(-b/(1000*params[a][0])))
            p[low]+=decay
            p[high]-=decay
        else:
            u,v = 1<<a,1<<b
            ideal ^= ((ideal>>a)&1)<<b
            p = p[x^(((x>>a)&1)<<b)]
            r = cal[a,b][0]/3
            p = (1-3*r)*p+r*(p[x^u]+p[x^v]+p[x^u^v])
    for i,(_,p10,p01) in enumerate(params):
        low,high = pairs[i]
        change = p[low]*p10-p[high]*p01
        p[low]-=change
        p[high]+=change
    if not np.allclose(p.sum(axis=0),1,atol=1e-11,rtol=0) or p.min() < -1e-12:
        raise ArithmeticError('population')
    return 1-p[ideal,np.arange(len(words))]


def optimize(params,cal,pool,training,local_io=False):
    return min((float(failure_batch(params,cal,item,training,late,local_io).mean()),late,item)
               for item in pool for late in (False,True))
