"""Static exact connected-block Clifford portfolio for R13; no noise used to select."""
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit,qpy,transpile
from qiskit.quantum_info import Clifford
from qiskit.synthesis import synth_clifford_full
from qiskit.transpiler import CouplingMap
from qiskit.transpiler.passes import CollectMultiQBlocks
from qiskit.converters import circuit_to_dag,dag_to_circuit
from qiskit.circuit.library import RZGate
import networkx as nx
import snapshot as snap
import json,sys,itertools
from functools import lru_cache
t=snap.build_target();out=Path(sys.argv[1]);prior=Path(sys.argv[2])
def metric(qc):
    assert snap.check_target(qc,t)
    return dict(ecr=int(qc.count_ops().get("ecr",0)),sx_x=int(sum(qc.count_ops().get(x,0) for x in ('sx','x'))),depth=qc.depth(),**snap.timed_idle(qc,False)[1])
def locmetric(qc,sites):
    count=qc.count_ops()
    durations=sum(snap.GATES[(op.operation.name,tuple(sites[qc.find_bit(q).index] for q in op.qubits))]['gate_length'] for op in qc.data)
    return int(count.get('ecr',0)),int(count.get('sx',0)+count.get('x',0)),durations
def bridge(path):
    L=len(path)-1
    if L==1:return [(path[0],path[1])]
    indices=[*range(L),*range(L-2,-1,-1),*range(1,L),*range(L-2,0,-1)]
    return [(path[i],path[i+1]) for i in indices]
def permutation_orders(n):
    # Frozen low-cardinality order family, disjoint from any noise.
    p=list(range(n));return list(dict.fromkeys([tuple(p),tuple(p[::-1]),tuple(p[1:]+p[:1]),tuple(p[::2]+p[1::2]),tuple(p[1::2]+p[::2])]))
def normalize(candidate):
    for i,op in enumerate(candidate.data):
        if op.operation.name=='rz':
            v=float(op.operation.params[0]);w=round(v/(np.pi/2))*(np.pi/2)
            if abs(v-w)>1e-12:raise ValueError('non-Clifford')
            candidate.data[i]=op.replace(operation=RZGate(w))
    return candidate
def keytable(c):return c.tableau.tobytes()
cache={}
def local_search(src,sites):
    exact=Clifford(src);key=(tuple(sites),keytable(exact))
    if key in cache:return cache[key]
    n=len(sites);old=locmetric(src,sites)
    cm=CouplingMap([[i,j] for i in range(n) for j in range(n) if i!=j and t.instruction_supported(operation_name='ecr',qargs=(sites[i],sites[j]))])
    graph=nx.Graph();graph.add_nodes_from(range(n));graph.add_edges_from(cm.get_edges())
    assert nx.is_connected(graph)
    best=None;bestm=old;trials=0;refusals=0
    for order in permutation_orders(n):
        pos={old:new for new,old in enumerate(order)}
        re=QuantumCircuit(n)
        for op in src.data:re.append(op.operation,[pos[src.find_bit(q).index] for q in op.qubits])
        ref=Clifford(re)
        for method in (None,'AG','greedy') if n<=3 else ('AG','greedy'):
            trials+=1
            try:
                syn=synth_clifford_full(ref,method=method)
                mapped=QuantumCircuit(n)
                for op in syn.data:
                    ids=[order[syn.find_bit(q).index] for q in op.qubits]
                    if op.operation.name=='cx' and not graph.has_edge(*ids):
                        for a,b in bridge(nx.shortest_path(graph,*ids)):mapped.cx(a,b)
                    else:mapped.append(op.operation,ids)
                cand=normalize(transpile(mapped,basis_gates=['ecr','rz','sx','x'],coupling_map=cm,optimization_level=1,routing_method='none',initial_layout=list(range(n)),seed_transpiler=19))
                if cand.num_qubits!=n or Clifford(cand)!=exact:raise ValueError('tableau mismatch')
                if not all(t.instruction_supported(operation_name=op.operation.name,qargs=tuple(sites[cand.find_bit(q).index] for q in op.qubits)) for op in cand.data):raise ValueError('target')
                m=locmetric(cand,sites)
                if m[2]<=old[2]+1e-6 and m<bestm:
                    bestm=m;best=cand
            except Exception:
                refusals+=1
    result=best,bestm,trials,refusals
    cache[key]=result
    return result
def rewrite(qc,size,back):
    d=circuit_to_dag(qc)
    p=CollectMultiQBlocks(max_block_size=size,collect_from_back=back);p.run(d)
    records=[]
    for block in p.property_set['block_list']:
        if sum(n.name=='ecr' for n in block)<2:continue
        wires=sorted(set(q for n in block for q in n.qargs),key=lambda q:d.find_bit(q).index)
        if not 2<=len(wires)<=size:continue
        pos={q:i for i,q in enumerate(wires)}
        sites=[d.find_bit(q).index for q in wires]
        src=QuantumCircuit(len(wires))
        for node in block:src.append(node.op,[pos[q] for q in node.qargs])
        old=locmetric(src,sites)
        candidate,m,trials,refusals=local_search(src,sites)
        row=dict(sites=sites,old=old,new=m,trial_count=trials,refused=refusals,accepted=candidate is not None,exact=True)
        if candidate is not None:
            d.replace_block_with_op(block,candidate.to_instruction(),pos,cycle_check=True)
        records.append(row)
    result=dag_to_circuit(d)
    names=list({op.operation.name for op in result.data if op.operation.name not in {'rz','sx','x','ecr','measure','reset','barrier','id'}})
    if names:result=result.decompose(gates_to_decompose=names)
    assert snap.check_target(result,t)
    assert qc.num_clbits==result.num_clbits==result.count_ops()['measure']
    return result,records
def rank(m):return (m['ecr'],m['asap_duration_ns'],m['idle_active_wire_ns'],m['sx_x'])
results={}
for b in 'xz':
    with (prior/f'rot-13-0-0-{b}-exact3.qpy').open('rb') as f:qc,=qpy.load(f)
    base=metric(qc);recs=[]
    # Static sequential portfolio: each size and direction eagerly searched
    # from latest incumbent; accept ECR/timing/idle/footprint non-regression
    # relative to *starting* 144-ECR challenger, and strict lexicographic gain.
    for size,back in itertools.product((4,5,6),(False,True)):
        cand,rows=rewrite(qc,size,back);before=metric(qc);after=metric(cand)
        admitted=(after['used_qubits']<=base['used_qubits'] and after['asap_duration_ns']<=base['asap_duration_ns']+1e-6 and after['idle_active_wire_ns']<=base['idle_active_wire_ns']+1e-6 and rank(after)<rank(before))
        row=dict(size=size,back=back,before=before,after=after,admitted=admitted,blocks=rows)
        recs.append(row)
        if admitted:qc=cand
        print(b,size,back,before['ecr'],after['ecr'],after['asap_duration_ns'],after['idle_active_wire_ns'],sum(x['accepted'] for x in rows),admitted,flush=True)
        with (out/f'winner-{b}.qpy').open('wb') as f:qpy.dump(qc,f)
        results[b]=dict(start=base,final=metric(qc),rows=recs)
        (out/'multiwire-results.json').write_text(json.dumps(results,indent=2)+'\n')
