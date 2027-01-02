"""Estimate frame risk from independent unlabelled records with calibrated readout."""
from math import isfinite,log,prod,sqrt,inf
from random import Random


def biases(flips):
    if not flips or any(type(e) not in (int,float) or not isfinite(e)
                        or not 0<=e<.5 for e in flips):
        raise ValueError('independent report rates in [0,1/2) required')
    a = prod(1-2*e for e in flips)
    return a


def parity(x):
    return x.bit_count()&1


def mask(rng,rates):
    return sum((rng.random()<p)<<i for i,p in enumerate(rates))


def pairs(records,flips,rng):
    biases(flips)
    extra = [2*e*(1-e) for e in flips]
    for y in records:
        if type(y) is not int or not 0<=y<1<<len(flips):
            raise ValueError('invalid report')
        yield y^mask(rng,extra),parity(y)


def train(records,flips,seed):
    """Empirical minimizer over binary lookup tables. Unseen cells use XOR."""
    votes = {}
    for x,label in pairs(records,flips,Random(seed)):
        votes[x] = votes.get(x,0)+1-2*label
    def predict(x):
        score = votes.get(x,0)
        return int(score<0) if score else parity(x)
    return predict


def choose(records,flips,candidates,seed,delta=.01):
    """One independent validation set. Candidates must be frozen before use."""
    a = biases(flips)
    if not (0<delta<1) or not candidates or 'xor' in candidates:
        raise ValueError('invalid confidence or candidate set')
    counts = dict.fromkeys(candidates,0)
    n = 0
    for x,label in pairs(records,flips,Random(seed)):
        n += 1
        for key,f in candidates.items():
            prediction = f(x)
            if prediction not in (0,1):
                raise ValueError('invalid frame')
            counts[key] += int(prediction!=label)
    if n==0:
        raise ValueError('empty validation')
    baseline = (1-a)/2
    # Two-sided, union over all frozen candidates. Check in proxy units first.
    width = sqrt((log(2*len(counts))-log(delta))/(2*n))
    if a<=width:
        return 'xor',{},inf
    radius = width/a
    risks = {key:(count/n-baseline)/a for key,count in counts.items()}
    if any(v+radius<0 or v-radius>1 for v in risks.values()):
        return 'xor',risks,radius
    key = min(risks,key=risks.get)
    return (key if risks[key]+radius<baseline else 'xor'),risks,radius
