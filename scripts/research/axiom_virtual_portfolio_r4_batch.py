"""Independent 1024-query panel under R3's documented 64-label call cap."""
import json,random,time,statistics,argparse
from pathlib import Path
from axiom_loop.quantum import virtual_portfolio as r3,virtual_portfolio_r4 as r4
SEED=721150

def study(reps):
    rng=random.Random(SEED);rows=[]
    for n in (12,64,128):
        if n==12:
            g=[('H',i) for i in range(n)]+[('CX',i,i+1) for i in range(n-1)]+[('T',i) for i in range(0,n,3)]+[('H',i) for i in range(n)]
        else:g=[gate for i in range(n) for gate in [('H',i),('T',i),('H',i)]]
        q=rng.sample(range(1<<n),1024) if n==12 else list(dict.fromkeys(rng.getrandbits(n) for _ in range(1024)))
        alltimes={v:[] for v in ('r3','r4')};result={}
        for rep in range(reps):
            for version in ('r3','r4') if rep%2 else ('r4','r3'):
                t=time.perf_counter_ns();obj=(r3.PreparedExactPortfolio if version=='r3' else r4.PreparedPortfolioR4)(n,g)
                chunk=64 if version=='r3' else len(q)
                a=[]
                for i in range(0,len(q),chunk):
                    p=obj.query(q[i:i+chunk]);assert p['status']=='EXACT';a.extend(p['probabilities'])
                alltimes[version].append(time.perf_counter_ns()-t);result[version]=a
            assert result['r3']==result['r4']
        if n==12:
            v,h=r3.dense_exact(n,g);assert result['r4']==[r3.amplitude_probability(v[j],h) for j in q]
        else:
            for x,p in zip(q,result['r4']):
                k=x.bit_count();a=r4.power(((2,-1,0,1),2),k);b=r4.power(((2,1,0,-1),2),n-k);assert r4.multiply(a,b)==p
        row={'width':n,'queries':len(q),'source_sha256':r4.digest([n,g]),'query_sha256':r4.digest(q),'result_sha256':r4.digest(result['r4']),'times_ns':alltimes,'speedup':statistics.median(alltimes['r3'])/statistics.median(alltimes['r4'])};rows.append(row);print(row,flush=True)
    return {'seed':SEED,'reps':reps,'scope':'cold prepare + 1024 distinct exact results; R3 16x64 call cap, R4 one call; same fixture and dependencies; analytical or dense reference','rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--reps',type=int,default=3);a=p.parse_args();a.out.write_text(json.dumps(study(a.reps),indent=2,sort_keys=True)+'\n')
