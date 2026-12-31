"""Replays uniform decoder from proved graph; compares min-cardinality independently."""
import itertools,collections,json,hashlib,time
from pathlib import Path
import numpy as np
import pymatching
from graph_bound import make_circuit,graph_from_dem,prove

def create_decoder(c,edges):
    m=pymatching.Matching()
    for u,v,l,p,_ in edges:
        ids={0} if l else set()
        if v>=c.num_detectors: m.add_boundary_edge(u,fault_ids=ids,weight=1,error_probability=float(p))
        else: m.add_edge(u,v,fault_ids=ids,weight=1,error_probability=float(p))
    assert m.num_detectors==c.num_detectors
    return m

def independent_cost(adj,terminals,synd):
    D={}
    for s in synd:
        todo=collections.deque([s]); ds={s:0}
        while todo:
            u=todo.popleft()
            for v in adj[u]:
                if v not in ds: ds[v]=ds[u]+1;todo.append(v)
        D[s]=ds
    def rec(xs):
        if not xs: return 0
        s,*rest=xs
        vals=[min(D[s][v] for v in terminals if v in D[s])+rec(rest)]
        for j,t in enumerate(rest):
            if t in D[s]: vals.append(D[s][t]+rec(rest[:j]+rest[j+1:]))
        return min(vals)
    return rec(list(synd))

def local_oracle(basis):
    c=make_circuit(basis,3);dem,es,n=graph_from_dem(c);N=c.num_detectors
    m=create_decoder(c,es)
    adj=[[] for _ in range(n)]
    for u,v,*_ in es:adj[u].append(v);adj[v].append(u)
    checks=bad=0;single_fail=0;double_fail=0
    for degree in range(3):
        for inds in itertools.combinations(range(len(es)),degree):
            synd=np.zeros(N,np.uint8); obs=0
            for i in inds:
                u,v,l,*_=es[i];synd[u]^=1
                if v<N:synd[v]^=1
                obs^=l
            pred,cost=m.decode(synd,return_weight=True)
            optimum=independent_cost(adj,range(N,n),np.flatnonzero(synd))
            if abs(cost-optimum)>1e-8:bad+=1
            if int(pred[0])!=obs:
                if degree<=1:single_fail+=1
                else:double_fail+=1
            checks+=1
    assert not bad and not single_fail and double_fail
    return dict(basis=basis,minimum_cardinality_checks=checks,differences=bad,weight0_or1_errors=single_fail,weight2_adverse_failures=double_fail)

def replay(basis,d,shots,seed):
    c=make_circuit(basis,d);_,es,_=graph_from_dem(c);m=create_decoder(c,es)
    sampler=c.compile_detector_sampler(seed=seed)
    fail=un=nonzero=0;digest=hashlib.sha256()
    for _ in range(0,shots,1000):
        n=min(1000,shots-_)
        ds,obs=sampler.sample(n,separate_observables=True)
        pred=m.decode_batch(ds); bad=(pred!=obs).any(axis=1)
        fail+=int(np.sum(bad)); un+=int(np.count_nonzero(obs)); nonzero+=int(np.sum(np.any(ds,axis=1)))
        digest.update(bad.tobytes())
    return dict(basis=basis,distance=d,shot_count=shots,seed=seed,failures=fail,uncorrected_failures=un,nonzero_syndrome_shots=nonzero,failures_sha256=digest.hexdigest())
if __name__=='__main__':
    out={'scope':'Replay of graph-derived uniform minimum-cardinality decoder. d3 exhaustive <=2-edge faults and independent shortest-path pairing cost; d23 phenomenological noisy memory actual shots. Replay not the exact joint bound.',
        'local':[local_oracle(b) for b in 'xz'],'runs':[replay(b,23,10000,7501+j) for j,b in enumerate('xz')]}
    Path(__file__).with_name('graph_replay_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
