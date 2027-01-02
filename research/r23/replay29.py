from pathlib import Path
from random import Random
import json
from replay28 import devices, candidates, optimize, verify
from coherent import losses


def cases(index,params,cal,t2,count=12,stress=False):
    n = len(params)
    for trial in range(count):
        rng = Random((29500 if stress else 29000)+index*100+trial)
        source = [tuple(rng.sample(range(n),2)) for _ in range(4*n*n)]
        words = rng.sample(range(1<<n),1<<n)
        def pairs(xs):
            return [(a,b,rng.uniform(-3.14,3.14)) for a,b in zip(xs[::2],xs[1::2])]
        train,test = pairs(words[:16]),pairs(words[16:])
        pool = list(candidates(n,source,cal))
        _,flag,old = optimize(params,cal,pool,words[:16],False)
        _,late,new = min((float(losses(params,t2,cal,item,f,train,.002).mean()),f,item)
                         for item in pool for f in (False,True))
        choices = [(old,flag),(new,late)]
        if stress:
            _,stress_late,robust = min((float(losses(params,t2,cal,item,f,train,.01,.001).mean()),f,item)
                                      for item in pool for f in (False,True))
            choices.append((robust,stress_late))
        for (layout,gates),_ in choices:
            inv = {p:i for i,p in enumerate(layout)}
            if verify(n,[(inv[a],inv[b]) for a,b in gates])!=verify(n,source):
                raise ArithmeticError('equivalence')
        yield source,test,choices


def profiles():
    t = json.loads(Path(__file__).with_name('t2.json').read_text())
    for name,p,c in devices():
        yield name,p,c,t[name]


if __name__=='__main__':
    import sys
    for i,(name,p,c,t) in enumerate(profiles()):
        for trial,(_,test,choices) in enumerate(cases(i,p,c,t,stress="--stress" in sys.argv)):
            scores = [[float(losses(p,t,c,item,f,test,z,l).mean()) for item,f in choices]
                      for z,l in [(0.,0.),(.002,0.),(.01,.001)]]
            print(json.dumps([name,trial,len(test),scores]),flush=True)
