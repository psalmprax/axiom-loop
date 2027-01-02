from pathlib import Path
import json
from random import Random
from calibrated import profile, candidates, select_exact, verify
from timed import optimize, failure_batch, schedule


def devices():
    root = Path(__file__).parent
    params = json.loads((root/'idle.json').read_text())
    for name,(_,snap) in json.loads((root/'snapshots.json').read_text()).items():
        yield name,params[name],profile(len(params[name]),snap['edges'])


def cases(index,params,cal):
    n = len(params)
    for trial in range(16):
        rng = Random(28100+100*index+trial)
        source = [tuple(rng.sample(range(n),2)) for _ in range(4*n*n)]
        words = rng.sample(range(1<<n),1<<n)
        pool = list(candidates(n,source,cal))
        baseline = select_exact(n,pool,cal)
        _,late,choice = optimize(params,cal,pool,words[:16],True)
        _,sync_late,sync = optimize(params,cal,pool,words[:16],False)
        for layout,gates in (baseline,choice,sync):
            inv = {p:i for i,p in enumerate(layout)}
            if verify(n,[(inv[a],inv[b]) for a,b in gates])!=verify(n,source):
                raise ArithmeticError('equivalence')
        yield source,words[16:],baseline,choice,late,sync,sync_late


if __name__=='__main__':
    for i,(name,params,cal) in enumerate(devices()):
        for trial,(_,test,old,new,late,sync,sync_late) in enumerate(cases(i,params,cal)):
            values = [float(failure_batch(params,cal,item,test,flag,local).mean())
                      for item,flag,local in [(old,False,False),(old,False,True),(new,late,True)]]
            print(json.dumps([name,trial,len(test),late,*values,
                  *[schedule(len(params),item[1],cal)[1] for item in (old,new)],float(failure_batch(params,cal,sync,test,sync_late).mean())]),flush=True)
