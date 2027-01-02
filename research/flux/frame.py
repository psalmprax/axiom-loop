"""Decode the R5 parity-biased family with independent ZZ faults and readout flips."""
from math import isfinite, sqrt

SEED = (2-sqrt(3))/4


def check(p):
    if type(p) not in (int,float) or not isfinite(p) or not 0<=p<=1:
        raise ValueError('probability')
    return p


def xor_rate(*rates):
    bias = 1.
    for rate in rates:
        bias *= 1-2*check(rate)
    return (1-bias)/2


def first_only(m,p,e):
    if type(m) is not int or m<1:
        raise ValueError('gate count')
    check(p)
    return xor_rate(e,p,p) if m>1 else check(e)


def chain(reports, faults, flips, seed=SEED):
    """Return recommended Z frame and conditional error. O(m) time, four weights."""
    check(seed)
    if not reports or len(reports)!=len(faults) or len(flips)!=len(reports):
        raise ValueError('length')
    # State indexes are the initial Fourier bit and most recent gate fault.
    w = [1-seed,0.,0.,seed]
    for y,p,e in zip(reports,faults,flips):
        if type(y) is not int or y not in (0,1):
            raise ValueError('bit')
        check(e)
        check(p)
        nxt = [0.]*4
        for i,v in enumerate(w):
            for f in (0,1):
                likelihood = e if (y^(i&1)^f) else 1-e
                nxt[(i&2)|f] += v*(p if f else 1-p)*likelihood
        total = sum(nxt)
        if total==0:
            raise ValueError('impossible report')
        w = [v/total for v in nxt]
    a,b = w[0]+w[3],w[1]+w[2]
    return int(b>a),min(a,b)


def distribution(faults,seed=SEED):
    """Exact enumeration for tests only. Bit zero is the first outcome."""
    m = len(faults)
    if not 1<=m<=15:
        raise ValueError('bounded enumeration')
    prob = [0.]*(1<<m)
    for bits in range(1<<m):
        v = 1.
        for i,p in enumerate(faults):
            v *= p if (bits>>i)&1 else 1-p
        raw = (bits^(bits<<1))&((1<<m)-1)
        prob[raw] += v*(1-seed)
        prob[raw^1] += v*seed
    return prob


def risk(prob,flips,policy):
    if len(prob)!=1<<len(flips):
        raise ValueError('dimension')
    weights = [[v if x.bit_count()%2==b else 0. for x,v in enumerate(prob)] for b in (0,1)]
    for i,e in enumerate(flips):
        for row in weights:
            for x in range(len(row)):
                if x>>i&1:
                    continue
                y = x^(1<<i)
                delta = (row[x]-row[y])*e
                row[x]-=delta
                row[y]+=delta
    error = 0.
    for y,(a,b) in enumerate(zip(*weights)):
        if a+b:
            bits = [(y>>i)&1 for i in range(len(flips))]
            error += a if policy(bits) else b
    return error


if __name__=='__main__':
    for m in (2,3,4,7,11,15):
        p,e = .01,.01
        ps,es = [p]*m,[e]*m
        prob = distribution(ps)
        old = risk(prob,es,lambda y:sum(y)%2)
        first = risk(prob,es,lambda y:y[0])
        best = risk(prob,es,lambda y:chain(y,ps,es)[0])
        assert abs(first-first_only(m,p,e))<1e-12
        assert abs(old-xor_rate(*es))<1e-12
        assert best<=min(old,first)+1e-12
        print(m+1,old,first,best)
    ps,es = [.01]*7,[.01]*7
    uniform = [1/128]*128
    print('uniform',risk(uniform,es,lambda y:sum(y)%2),
          risk(uniform,es,lambda y:y[0]),risk(uniform,es,lambda y:chain(y,ps,es)[0]))


def decode(reports,faults,flips,*,parity_family=False,seed=SEED):
    """Use a declared preparation contract. Unknown preparations get raw parity."""
    if type(parity_family) is not bool or not reports or any(type(v) is not int or v not in (0,1) for v in reports):
        raise ValueError('invalid contract or record')
    if not parity_family:
        return sum(reports)%2
    return chain(reports,faults,flips,seed)[0]
