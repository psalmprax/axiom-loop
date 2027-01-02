"""Small exact checks and analytical witness read budgets."""
from fractions import Fraction as F
from itertools import product
from math import prod, sqrt
from paired import tail,parity


def known_equal_rate(disagreement):
    if not 0<=disagreement<=.5:
        raise ValueError('incompatible population disagreement')
    return (1-sqrt(1-2*disagreement))/2


def check():
    # Primary noise can be nonuniform and correlated across its own bits.
    noise = [F(i,36) for i in range(1,9)]
    b = F(3,25)
    for u in range(8):
        for table in range(256):
            f = lambda x:(table>>x)&1
            r = sum(p for i,p in enumerate(noise) if f(u^i)!=parity(u))
            proxy = sum(p*(b if f(u^i)==parity(u) else 1-b) for i,p in enumerate(noise))
            assert proxy==b+(1-2*b)*r
    for e in [F(1,100),F(1,25)]:
        d = 2*e*(1-e)
        assert abs(known_equal_rate(d)-float(e))<1e-14
        print('equal readers',float(e),float(d))
    # Three independent readers with unknown, different bit error rates.
    rates = [F(1,100),F(3,100),F(1,10)]
    corr = [F(0)]*3
    for bits in product(range(2),repeat=3):
        mass = prod(e if v else 1-e for e,v in zip(rates,bits))
        for i in range(3):
            corr[i]+=mass*(-1)**(bits[i]^bits[(i+1)%3])
    for i,e in enumerate(rates):
        assert corr[i]*corr[i-1]/corr[(i+1)%3]==(1-2*e)**2
    # Common upstream flip makes arbitrarily many downstream reports ambiguous.
    # Both worlds have V=U XOR C distributed as Bernoulli(0.10).
    for hidden,common in ((F(1,10),F(0)),(F(0),F(1,10))):
        assert hidden+common-2*hidden*common==F(1,10)
        primary = common+rates[0]-2*common*rates[0]
        print('copy vs zero',float(primary),float(hidden))
    assert tail(0,0)==1 and tail(2,3)==F(1,2) and tail(3,3)==F(1,8)
    print('2048 exact identity checks passed')


def budget(width,rate=F(1,100),target=F(1,100)):
    # Exact per-bit majority error. Union bound avoids huge rational powers.
    for r in range(1,102,2):
        from math import comb
        p = sum(comb(r,k)*rate**k*(1-rate)**(r-k) for k in range(r//2+1,r+1))
        if width*p<=target:
            return r,float(width*p)
    raise ValueError('budget exhausted')


if __name__=='__main__':
    check()
    for m in (7,15,99,999,10**6,10**9):
        print('width, witness reads and upper bound',m,budget(m))
