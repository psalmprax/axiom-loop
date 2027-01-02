"""Simulated eight-wire records. Only the evaluator sees the latent law."""
from random import Random
from blind import parity,train,choose,mask
from frame import distribution,chain,risk

m = 7
ps = [.01]*m
es = [.01]*m
size = 1<<m


def records(prior,n,seed):
    rng = Random(seed)
    return [u^mask(rng,es) for u in rng.choices(range(size),weights=prior,k=n)]


def exact(prior,f):
    return risk(prior,es,lambda bits:f(sum(b<<i for i,b in enumerate(bits))))


def r6(x):
    return chain([(x>>i)&1 for i in range(m)],ps,es)[0]


def panel():
    matched = distribution(ps)
    uniform = [1/size]*size
    zero = distribution(ps,seed=0.)
    # An alternate preparation, a mixture of four X-basis records before faults.
    alternate = [sum(zero[x^c] for c in (3,28,82,109))/4 for x in range(size)]
    for i,(name,prior) in enumerate([('matched',matched),('uniform',uniform),('alternate',alternate)]):
        base = 7000+10*i
        learned = train(records(prior,20000,base),es,base+1)
        options = {'R6':r6,'first':lambda x:x&1,'learned':learned}
        winner,est,radius = choose(records(prior,20000,base+2),es,options,base+3)
        scores = {k:exact(prior,f) for k,f in dict(options,xor=parity).items()}
        print(name,winner,scores,est,radius)
        assert scores[winner]<=scores['xor']+1e-12
        if name=='uniform':
            assert winner=='xor'
        if name=='alternate':
            assert winner=='learned'
    # Confidence becomes vacuous for long records, even with no proxy errors.
    assert choose([0]*100,[.01]*999,{'zero':lambda x:0},7)[0]=='xor'


if __name__=='__main__':
    panel()
