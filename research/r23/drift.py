"""Two historical snapshots per device. No QPU jobs."""
from calibrated import select_exact, candidates, profile, select, failure, forward, verify, depth, Random
from pathlib import Path
import json


def panel(name, snapshots):
    old,new = snapshots
    n = 1+max(a for a,b,r,t in old['edges'])
    train = profile(n,old['edges'])
    test = profile(n,new['edges'])
    assert train.keys()==test.keys() and old['date']<new['date']
    totals = {k:[0,0,0.,0.] for k in ('fixed','blind','stale','refreshed','exact')}
    wins = [0,0,0]
    for seed in range(27100,27132):
        rng = Random(seed + 1000*['manila','jakarta','nairobi'].index(name))
        source = [tuple(rng.sample(range(n),2)) for _ in range(4*n*n)]
        pool = list(candidates(n,source,train))
        expected = verify(n,source)
        for layout,g in pool:
            inv = {p:i for i,p in enumerate(layout)}
            assert all(op in test for op in g)
            assert verify(n,[(inv[a],inv[b]) for a,b in g])==expected
        chosen = [pool[0],min(pool,key=lambda x:(len(x[1]),depth(n,x[1]))),
                  select(n,pool,train),select(n,pool,test),select_exact(n,pool,test)]
        errors = []
        for k,(_,g) in zip(totals,chosen):
            err = failure(n,g,test)
            if abs(err-forward(n,g,test))>1e-11:
                raise ArithmeticError('population mismatch')
            errors.append(err)
            for i,v in enumerate((len(g),depth(n,g),failure(n,g,train),err)):
                totals[k][i]+=v
        if errors[4]>min(errors)+1e-12:
            raise ArithmeticError('selection regression')
        diff = errors[4]-errors[1]
        wins[0 if diff<-1e-12 else 2 if diff>1e-12 else 1]+=1
    print(name,totals,wins,flush=True)


if __name__=='__main__':
    for device,pair in json.loads(Path(__file__).with_name('snapshots.json').read_text()).items():
        panel(device,pair)
