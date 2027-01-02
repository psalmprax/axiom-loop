"""Fresh preparations, no trial discarded. Only evaluation uses the hidden prior."""
from random import Random
from statistics import mean
from collections import Counter
from blind import train,choose,parity
from blind_panel import records,exact,r6,es,ps,size
from frame import distribution


def stress():
    zero = distribution(ps,seed=0.)
    rng = Random(73041)
    report = []
    for trial in range(32):
        words = rng.sample(range(size),[2,4,8,16][trial%4])
        prior = [sum(zero[x^w] for w in words)/len(words) for x in range(size)]
        seed = 90000+trial*10
        learned = train(records(prior,5000,seed),es,seed+1)
        options = {'R6':r6,'first':lambda x:x&1,'learned':learned}
        winner,_,_ = choose(records(prior,5000,seed+2),es,options,seed+3,delta=.01/32)
        selected = parity if winner=='xor' else options[winner]
        report.append((winner,exact(prior,selected),exact(prior,learned),exact(prior,parity)))
    print(Counter(r[0] for r in report))
    print('selected, learned, xor',*[mean(r[i] for r in report) for i in (1,2,3)])
    print('worst selected excess',max(r[1]-r[3] for r in report))
    assert all(r[1]<=r[3]+1e-12 for r in report)


if __name__=='__main__':
    stress()
