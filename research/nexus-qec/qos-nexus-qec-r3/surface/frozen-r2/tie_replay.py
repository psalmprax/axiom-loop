"""Actual integer weighted decoder and independent weighted shortest-path pairing controls."""
import itertools,heapq,json,hashlib
from pathlib import Path
import numpy as np
import pymatching
from graph_bound import make_circuit,graph_from_dem
from tiebound import M

def weighted_decoder(c,es,seed):
    N=c.num_detectors
    rng=np.random.default_rng(seed)
    jitter=rng.integers(0,M,size=len(es),dtype=np.int64)
    B=(M-1)*len(es)+1
    assert B+M-1<2**24
    weights=B+jitter
    m=pymatching.Matching()
    for (u,v,l,p,_),w in zip(es,weights):
        ids={0} if l else set()
        args=dict(fault_ids=ids,weight=int(w),error_probability=float(p))
        if v>=N:m.add_boundary_edge(u,**args)
        else:m.add_edge(u,v,**args)
    assert m.num_detectors==N
    actual=sorted(int(data['weight']) for u,v,data in m.edges());assert actual==sorted(weights.tolist())
    return m,weights,jitter

def independent_cost(adj,terminals,synd):
    D={}
    for s in synd:
        todo=[(0,int(s))];ds={int(s):0}
        while todo:
            cost,u=heapq.heappop(todo)
            if ds[u]!=cost:continue
            for v,w in adj[u]:
                c=cost+w
                if c<ds.get(v,10**18):ds[v]=c;heapq.heappush(todo,(c,v))
        D[s]=ds
    def rec(xs):
        if not xs:return 0
        s,*rest=xs
        vals=[min(D[s][v] for v in terminals if v in D[s])+rec(rest)]
        for j,t in enumerate(rest):
            if t in D[s]:vals.append(D[s][t]+rec(rest[:j]+rest[j+1:]))
        return min(vals)
    return rec(list(synd))
def oracle(b):
    c=make_circuit(b,3);_,es,n=graph_from_dem(c); N=c.num_detectors
    m,w,j=weighted_decoder(c,es,913)
    adj=[[] for _ in range(n)]
    for (u,v,*_),z in zip(es,w):adj[u].append((v,int(z)));adj[v].append((u,int(z)))
    count=mismatches=fails1=fails2=0
    for degree in range(3):
        for inds in itertools.combinations(range(len(es)),degree):
            synd=np.zeros(N,np.uint8);o=0
            for i in inds:
                u,v,l,*_=es[i];synd[u]^=1
                if v<N:synd[v]^=1
                o^=l
            pred,cost=m.decode(synd,return_weight=True)
            optimum=independent_cost(adj,range(N,n),np.flatnonzero(synd))
            if abs(cost-optimum)>0.01:mismatches+=1
            if int(pred[0])!=o:
                if degree<=1:fails1+=1
                else:fails2+=1
            count+=1
    assert not mismatches and not fails1 and fails2
    return dict(basis=b,checks=count,weight_mismatches=mismatches,weight0_or1_failures=fails1,weight2_adverse_failures=fails2)
def replay(b,d,shots=100000):
    c=make_circuit(b,d);_,es,_=graph_from_dem(c);N=c.num_detectors
    seed=910001 if b=='x' else 910002
    sampler=c.compile_detector_sampler(seed=seed)
    results=[];fail=0;uncorrected=0
    for batch in range(10):
        ds,obs=sampler.sample(shots//10,separate_observables=True)
        m,w,j=weighted_decoder(c,es,920000+batch+(100 if b=='z' else 0))
        pred=m.decode_batch(ds);bad=(pred!=obs).any(axis=1)
        fail+=int(np.sum(bad));uncorrected+=int(np.count_nonzero(obs))
        results.append(dict(batch=batch,secondary_seed=920000+batch+(100 if b=='z' else 0),failures=int(np.sum(bad)),max_weight=int(w.max()),secondary_hash=hashlib.sha256(j.tobytes()).hexdigest()))
    return dict(basis=b,distance=d,independent_noise_seed=seed,shots=shots,logical_failures=fail,uncorrected_failures=uncorrected,batches=results)
if __name__=='__main__':
    out={'scope':'Actual integer tie-randomized graph decoder; independently weighted shortest-path oracle, actual noisy memory replay. The theorem averages over independent secondary weights, not a particular fixed seed.','local':[oracle(b) for b in 'xz'],'runs':[replay(b,13) for b in 'xz']}
    Path(__file__).with_name('tie_replay_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
