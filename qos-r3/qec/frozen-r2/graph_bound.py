"""Rigorous union bound for independent graphlike phenomenological surface-memory faults."""
import argparse,collections,hashlib,json,math
from fractions import Fraction
from pathlib import Path
import numpy as np
import stim,pymatching

def make_circuit(basis,d):
    # Independent X and Z data-error mechanisms at each round start.
    # No gate errors; readout faults on all ancillas and final data.
    c=stim.Circuit.generated('surface_code:rotated_memory_'+basis,distance=d,rounds=d,
        before_round_data_depolarization=.001,before_measure_flip_probability=.001)
    return stim.Circuit('\n'.join(s.replace('DEPOLARIZE1','X_ERROR')+'\n'+s.replace('DEPOLARIZE1','Z_ERROR')
        if 'DEPOLARIZE1' in s else s for s in str(c).splitlines()))
def graph_from_dem(c):
    dem=c.detector_error_model(decompose_errors=False)
    mechanisms=collections.defaultdict(list)
    kmap={float((1-Fraction(998,1000)**k)/2):k for k in range(1,9)}
    for inst in dem.flattened():
        if inst.type!='error': continue
        ts=inst.targets_copy()
        assert all(t.is_relative_detector_id() or (t.is_logical_observable_id() and t.val==0) for t in ts)
        vs=tuple(sorted(t.val for t in ts if t.is_relative_detector_id()))
        l=sum(t.is_logical_observable_id() for t in ts)%2
        assert len(vs) in (1,2) and len(set(vs))==len(vs)
        assert not l or len(vs)==1
        # The source circuit has equal independent Bernoulli faults p=1/1000.
        # DEM combines identical signatures by parity. Recover multiplicity exactly
        # from p=(1-(1-2/1000)^k)/2 and refuse any unknown float representation.
        p=float(inst.args_copy()[0])
        candidates=[k for v,k in kmap.items() if abs(v-p)<1e-14]
        assert len(candidates)==1,(p,candidates)
        mechanisms[(vs,l)].append(candidates[0])
    edges=[]; end=c.num_detectors
    for (vs,l),ns in sorted(mechanisms.items()):
        p=(1-Fraction(998,1000)**sum(ns))/2
        if len(vs)==1: vs=(*vs,end); end+=1
        edges.append((vs[0],vs[1],l,p,sum(ns)))
    assert len({(u,v) for u,v,_,_,_ in edges})==len(edges)
    return dem,edges,end

def prove(c):
    dem,edges,n=graph_from_dem(c); N=c.num_detectors
    # Graph-only exact rational probabilities and all weights integer 1.
    adj=[[] for _ in range(n)]; boundary=[[],[]]
    for j,(u,v,l,p,multiplicity) in enumerate(edges):
        adj[u].append((v,j));adj[v].append((u,j))
        if v>=N:
            assert u<N
            boundary[l].append(v)
    # All internal edges have L=0. Only paths between opposite boundary labels
    # are logical. Multi-source BFS proves shortest such path.
    Q=collections.deque(boundary[0]); dist={v:0 for v in Q}
    while Q:
        u=Q.popleft()
        for v,_ in adj[u]:
            if v not in dist: dist[v]=dist[u]+1;Q.append(v)
    d=min(dist[v] for v in boundary[1] if v in dist)
    assert d==len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False))
    # For fixed path E, >=half errors implies sum (2F_i-1)>=0.
    # Markov with rational 32: P<=prod[(1-p_i)/32+32*p_i].
    # Each nonbacktracking continuation has total weight <=r. Include cycles
    # too (overcounting); odd boundary path necessarily starts at label-1 leaf.
    # Restrict starting edge to that leaf, then overcount all continuations.
    ps={p for _,_,_,p,_ in edges}
    a=Fraction(32); wg={p:(1-p)/a+a*p for p in ps}
    weights=[wg[p] for _,_,_,p,_ in edges]
    W=sum(weights[adj[v][0][1]] for v in boundary[1])
    r=max(sum(weights[j] for _,j in v)-min(weights[j] for _,j in v) for v in adj if v)
    assert 0<r<1
    ub=min(Fraction(1),W*r**(d-1)/(1-r))
    joint=min(Fraction(1),100000*ub)
    # avoid reporting a rounded-down float as upper bound
    U=10**30
    def ceilstr(x):
        a=(x.numerator*U+x.denominator-1)//x.denominator
        return f'{a//U}.{a%U:030}'
    row={'physical_data_and_measurement_qubits':len(c.get_final_qubit_coordinates()),'detectors':N,'unique_edges':len(edges),
         'raw_independent_faults':sum(k for *_,k in edges),'maximum_degree':max(map(len,adj)),'shortest_logical_path':d,
         'logical_boundary_leaves':[len(v) for v in boundary],'uniform_weight_decoder':True,
         'r_upper':ceilstr(r),'W_upper':ceilstr(W),'max_edge_p':ceilstr(max(ps)),
         'per_logical_failure_upper':ceilstr(ub),'joint_100k_failure_upper':ceilstr(joint),
         'joint_target_pass':joint<Fraction(1,2000),'physical_qubits_for_100k':100000*len(c.get_final_qubit_coordinates()),
         'exact_bound_sha256':hashlib.sha256(f'{joint.numerator}/{joint.denominator}'.encode()).hexdigest(),
         'circuit_sha256':hashlib.sha256(str(c).encode()).hexdigest(),'dem_sha256':hashlib.sha256(str(dem).encode()).hexdigest()}
    return row,edges

def main():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);a.add_argument('--distances',nargs='+',type=int,default=[15,21,25,31,35]);args=a.parse_args()
    rows=[]
    for basis in 'xz':
        for d in args.distances:
            row,_=prove(make_circuit(basis,d));row['basis']=basis;row['distance']=d;rows.append(row);print(json.dumps(row),flush=True)
    args.out.write_text(json.dumps({'scope':'Graphlike independent phenomenological surface-memory model. Independent X and Z data errors and readout faults, p=0.1%; ideal gates/reset; uniform minimum-cardinality decoding, not full circuit-level depolarizing model. Separate X/Z memories. Under union bound, no cross-block independence assumption is needed beyond each block noise-model assumptions.','rows':rows},indent=2)+'\n')
if __name__=='__main__': main()
