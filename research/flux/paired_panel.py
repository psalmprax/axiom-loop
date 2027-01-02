"""Compare controllers at 10,000 complete reports per preparation."""
from random import Random
from fractions import Fraction
from statistics import mean
from blind import parity,train,choose,mask,pairs
from blind_panel import records,exact,es,ps,size,r6
from frame import distribution
from paired import learn,select

def twin(prior,n,seed):
    rng = Random(seed)
    for u in rng.choices(range(size),weights=prior,k=n):
        yield u^mask(rng,es),parity(u^mask(rng,es))


def run(panel=0):
    base = distribution(ps,seed=0.)
    rng = Random(73041+panel)
    rows = []
    alpha = Fraction(1,3200)
    for trial in range(32):
        words = rng.sample(range(size),[2,4,8,16][trial%4])
        prior = [sum(base[x^w] for w in words)/len(words) for x in range(size)]
        seed = 90000+panel*1000+trial*10
        a = train(records(prior,5000,seed),es,seed+1)
        validation = records(prior,5000,seed+2)
        options = {'R6':r6,'first':lambda x:x&1,'learned':a}
        old = choose(validation,es,options,seed+3,delta=float(alpha))[0]
        single = choose(validation,es,{'learned':a},seed+3,delta=float(alpha))[0]
        paired = select(pairs(validation,es,Random(seed+3)),a,alpha)
        b = learn(twin(prior,2500,seed+4))
        independent = select(twin(prior,2500,seed+5),b,alpha)
        x = exact(prior,parity)
        ra,rb = exact(prior,a),exact(prior,b)
        rows.append([x,exact(prior,options.get(old,parity)),ra if single!='xor' else x,
                     ra if paired else x,rb if independent else x,ra,rb])
    for name,col in zip(['xor','R7','R7-single','R7-sign','R8-twin','raw-R7','raw-R8'],zip(*rows)):
        diff = [v-r[0] for v,r in zip(col,rows)]
        print(name,mean(col),sum(d < -1e-12 for d in diff),sum(d>1e-12 for d in diff))

if __name__=='__main__':
    for panel in (0,1):
        print("panel",panel)
        run(panel)
