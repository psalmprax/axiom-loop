"""Frame learning with an independent witness. No calibration input."""
from math import comb
from fractions import Fraction
from blind import parity


def learn(pairs):
    votes = {}
    for x,label in pairs:
        if label not in (0,1):
            raise ValueError('frame bit')
        votes[x] = votes.get(x,0)+1-2*label
    def predict(x):
        v = votes.get(x,0)
        return int(v<0) if v else parity(x)
    return predict


def tail(wins,n):
    """Exact one-sided conditional sign test under the tie null."""
    if type(n) is not int or type(wins) is not int or not 0<=wins<=n:
        raise ValueError('counts')
    if wins==0:
        return Fraction(1)
    term = total = comb(n,wins)
    for k in range(wins,n):
        term = term*(n-k)//(k+1)
        total += term
    return Fraction(total,1<<n)


def select(pairs,candidate,alpha):
    """Single frozen challenger. Validation must be independent of training."""
    if not 0<alpha<1:
        raise ValueError('alpha')
    wins = disagreements = 0
    for x,label in pairs:
        pred = candidate(x)
        if pred not in (0,1) or label not in (0,1):
            raise ValueError('binary outcome required')
        if pred!=parity(x):
            disagreements+=1
            wins+=pred==label
    return tail(wins,disagreements)<=alpha
