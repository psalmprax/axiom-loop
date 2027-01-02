"""Enumerate every three-bit deterministic policy at heterogeneous rates."""
from fractions import Fraction as F
from math import prod
from blind import parity

def prob(x,ps):
    return prod(e if x>>i&1 else 1-e for i,e in enumerate(ps))

def audit():
    rates = [F(1,100),F(1,8),F(1,5)]
    extra = [2*e*(1-e) for e in rates]
    a = prod(1-2*e for e in rates)
    p = [prob(x,rates) for x in range(8)]
    q = [prob(x,extra) for x in range(8)]
    for u in range(8):
        for table in range(256):
            f = lambda x:(table>>x)&1
            risk = sum(p[n] for n in range(8) if f(u^n)!=parity(u))
            proxy = sum(p[n]*q[m] for n in range(8) for m in range(8)
                        if f(u^n^m)!=parity(u^n))
            assert proxy==(1-a)/2+a*risk
    print('2048 exact identities')
    # Identical report law, opposite optimal decisions for a reported one.
    for rate,prior in [(F(1,100),F(2,49)),(F(1,25),F(1,92))]:
        assert rate+prior*(1-2*rate)==F(1,20)
        print('report prevalence 1/20, XOR risk',rate,'constant zero risk',prior)

if __name__=='__main__':
    audit()
