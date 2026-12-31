"""Exact fixed-point nonbacktracking upper bound for projected weighted matching.

For any simple logical path P, event that minimum-weight correction errs
implies sum_{e in P} w_e(2I_e-1)>=0. Independent categorical locations can
contribute at most one edge. Occupancy dominates parity; joint occupancy
moments ≤ product q_e (union over distinct assigned locations, then relax
injectivity). Rational Markov with base101/100 bounds path event by product
((1-q_e)/a^w + q_e a^w). Count all nonbacktracking walks as overcount.
All rounding is upward integer arithmetic, with certified geometric tail.
"""
from pathlib import Path
import argparse,hashlib,json,time
from fractions import Fraction
import numpy as np
S=10**9
A=10**30
B=Fraction(101,100)
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(path,K=256):
    t=time.perf_counter();g=json.loads(Path(path).read_text());edges=g['graph'];n=g['vertices'];a=g['boundary1'];z=g['boundary0']
    assert len(edges)==g['edges'] and len(a)==g['boundaries'][1] and len(z)==g['boundaries'][0] and set(a).isdisjoint(z)
    # Independently reverify every rational edge factor from q and integer weight.
    checked=set()
    for i,j,l,num,w,top in edges:
        assert 0<=i<j<n and 0<num<7500 and 1<=w<1000 and 0<top<S
        if l:assert j in a and i<g['projected_detectors']
        if j in z:assert not l
        key=(num,w,top)
        if key not in checked:
            checked.add(key);q=Fraction(num,g['edge_q_denominator']);a0=B**w
            f=(1-q)/a0+q*a0
            assert Fraction(top,S)>=f and Fraction(top-1,S)<f
    u=np.array([v for e in edges for v in e[:2]],np.int64);v=u.reshape(-1,2)[:,::-1].ravel()
    w=np.repeat(np.array([e[-1] for e in edges],dtype=object),2);rev=np.arange(len(u))^1
    assert len({tuple(e[:2]) for e in edges})==len(edges)
    # Upper row norm of outgoing nonbacktracking transition.
    sums=np.zeros(n,dtype=object);np.add.at(sums,u,w)
    r=max(sums[v]-w[rev]);assert 0<r<S
    # Positive boundary leaves have degree one. Distances are independently
    # verified by breadth-first search of the exact graph.
    deg=np.bincount(u,minlength=n);assert all(deg[x]==1 for x in a+z)
    adj=[[] for _ in range(n)]
    for i,j,*_ in edges:adj[i].append(j);adj[j].append(i)
    dist={i:0 for i in a};queue=list(a)
    for i in queue:
        for j in adj[i]:
            if j not in dist:dist[j]=dist[i]+1;queue.append(j)
    shortest=min(dist[i] for i in z);assert shortest>=g['distance']
    mass=np.where(np.isin(u,a),w*(A//S),0);terminal=np.isin(v,z);pathsum=int(sum(mass[terminal]))
    for k in range(1,K):
        sums=np.zeros(n,dtype=object);np.add.at(sums,v,mass)
        before=sums[u]-mass[rev];assert min(before)>=0
        mass=(before*w+S-1)//S
        pathsum+=int(sum(mass[terminal]))
    frontier=int(sum(mass))
    finite=Fraction(pathsum,A);tail=Fraction(frontier,A)*Fraction(r,S-r);upper=min(Fraction(1),finite+tail)
    result={'passed':True,'graph_sha256':h(path),'basis':g['basis'],'distance':g['distance'],'physical_qubits':g['physical_qubits'],
        'scope':'exact rational upper for specified projected integer minimum-weight decoder and independent categorical gate/idle/reset/readout model. Not full correlated MWPM, hardware, or generic quantum computation.',
        'edge_weight_types_verified':len(checked),'shortest_logical_boundary_path':shortest,'row_norm_upper':str(Fraction(r,S)),'steps':K,
        'finite_upper':str(finite),'tail_upper':str(tail),'per_memory_upper':str(upper),'per_memory_upper_float_display':float(upper),
        'one_basis_10M_union_upper':str(min(Fraction(1),10_000_000*upper)),'one_basis_target_5e_minus_16_pass':upper<Fraction(5,10**16),'wall_seconds':time.perf_counter()-t}
    return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('graph',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--steps',type=int,default=256)
 a=p.parse_args();r=run(a.graph,a.steps);a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True))
