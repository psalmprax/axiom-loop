"""FLUX R3. Exact audit of an order reversal hidden by coordinate support."""
from fractions import Fraction as F
from itertools import product
from flux import parse
from domain import fidelity

P = '3 | 0>1 2>1'
Q = '3 | 2>1 0>1'
P_NOISE = F(1,100)


def parity(x):
    return x.bit_count() & 1


def probabilities(m,even=F(1,2),bias=F(1,2)):
    if m not in (3,6) or not 0<=even<=1 or not 0<=bias<1:
        raise ValueError('code parameters')
    return [(even if parity(x)==0 else 1-even)*(1+bias*(-1)**parity(x&m))/4
            for x in range(8)]


def overlap(sig,q,p):
    weights = (1,)+tuple((1-2*p)**v for v in sig.spectrum())
    return sum(a*b*weights[x^y] for x,a in enumerate(q) for y,b in enumerate(q))


def audit():
    a,b = parse(P),parse(Q)
    assert a.rows==b.rows==(1,7,4)
    assert a.marks==(2,3) and b.marks==(2,6)
    assert fidelity(a,(1,2,4))==fidelity(b,(1,2,4))==F(9801,10000)
    edges = ('0>1','1>0','1>2','2>1')
    short = {'3 | '+' '.join(seq) for k in range(3) for seq in product(edges,repeat=k)
             if parse('3 | '+' '.join(seq)).rows==a.rows}
    assert short=={P,Q}
    for m in (3,6):
        q = probabilities(m)
        assert sum(q)==1 and min(q)>0
        assert all(sum(q[x] for x in range(8) if x>>i&1)==F(1,2) for i in range(3))
        scores = [overlap(s,q,P_NOISE) for s in (a,b)]
        assert sorted(scores)==[F(9801,10000),F(39204+99,40000)]
        assert (scores[0]>scores[1])==(m==3)
        upper = 1-F(3,8)*(1-(1-2*P_NOISE)**3)
        assert upper<min(scores)
        print(m,scores,'upper bound for 3+ gates',float(upper))
        for sig in (a,b):
            for bias,p in product([F(0),F(1,4),F(1,2),F(3,4)],[F(1,100),F(1,5)]):
                expected = (1-p)**2 + (bias**2*p*(1-p) if m in sig.marks else 0)
                assert overlap(sig,probabilities(m,F(1,2),bias),p)==expected
                for j in range(9):
                    assert overlap(sig,probabilities(m,F(j,8),bias),p)>=expected


if __name__=='__main__':
    audit()
