"""Exact topology-constrained local-Clifford quotient synthesis.

For n<=4, enumerate Pauli quarter-turn (nonlocal Clifford) sequences
up to length 3, quotienting by arbitrary final single-wire Clifford
symplectic transforms.  Each local-equivalence match is recovered and
checked by full signed tableau equality before native lowering.
"""
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit,qpy,transpile
from qiskit.quantum_info import Clifford
from qiskit.synthesis import synth_clifford_full
from qiskit.transpiler import CouplingMap
from qiskit.transpiler.passes import CollectMultiQBlocks
from qiskit.converters import circuit_to_dag,dag_to_circuit
from qiskit.circuit.library import RZGate
import snapshot as snap
import json,itertools,sys
from functools import lru_cache

t=snap.build_target();out=Path(sys.argv[1]);prior=Path(sys.argv[2])
def metric(qc):
    assert snap.check_target(qc,t)
    return dict(ecr=int(qc.count_ops().get("ecr",0)),sx_x=int(sum(qc.count_ops().get(x,0) for x in ('sx','x'))),depth=qc.depth(),**snap.timed_idle(qc,False)[1])
def locmetric(qc,sites):
    count=qc.count_ops()
    durations=sum(snap.GATES[(op.operation.name,tuple(sites[qc.find_bit(q).index] for q in op.qubits))]['gate_length'] for op in qc.data)
    return int(count.get('ecr',0)),int(count.get('sx',0)+count.get('x',0)),durations

def rows_of(cl):
    n=cl.num_qubits
    return tuple(sum(int(x)<<i for i,x in enumerate(r)) for r in cl.symplectic_matrix)
def canonical(rows,n):
    # Right column action of independent output 1q symplectic maps
    # permutes each nonzero pair-span triple.
    cs=[sum(((row>>i)&1)<<j for j,row in enumerate(rows)) for i in range(2*n)]
    return tuple(tuple(sorted((cs[i],cs[n+i],cs[i]^cs[n+i]))) for i in range(n))
def axis_bits(i,axis,n):
    return ((1<<i) if axis in ('X','Y') else 0)|((1<<(n+i)) if axis in ('Z','Y') else 0)
def transvection(rows,p,n):
    # Omega(v,p) using X/Z halves; exact GF2.
    mask=(1<<n)-1;swap=((p&mask)<<n)|(p>>n)
    return tuple(v^p if (v&swap).bit_count()%2 else v for v in rows)
def rotate_pair(qc,a,b,A,B):
    # RZZ(pi/2) is S⊗S CZ up to global phase. Conjugate axes.
    for i,axis in ((a,A),(b,B)):
        if axis=='X':qc.h(i)
        elif axis=='Y':qc.sdg(i);qc.h(i)
    qc.cz(a,b);qc.s(a);qc.s(b)
    for i,axis in ((a,A),(b,B)):
        if axis=='X':qc.h(i)
        elif axis=='Y':qc.h(i);qc.s(i)
@lru_cache(maxsize=32)
def bank(n,edges,maxdepth):
    actions=[]
    for a,b in edges:
        for A,B in itertools.product('XYZ',repeat=2):
            q=QuantumCircuit(n);rotate_pair(q,a,b,A,B)
            p=axis_bits(a,A,n)^axis_bits(b,B,n)
            ident=tuple(1<<i for i in range(2*n))
            assert rows_of(Clifford(q))==transvection(ident,p,n)
            actions.append((a,b,A,B,p))
    ident=tuple(1<<i for i in range(2*n))
    seen={canonical(ident,n):(ident,())};front=[(ident,())];counts=[1]
    for depth in range(1,maxdepth+1):
        next=[]
        for rows,seq in front:
            for j,act in enumerate(actions):
                r=transvection(rows,act[-1],n);key=canonical(r,n)
                if key not in seen:
                    record=r,seq+(j,);seen[key]=record;next.append(record)
        counts.append(len(next));front=next
    return seen,actions,counts
def normalize(candidate):
    for i,op in enumerate(candidate.data):
        if op.operation.name=='rz':
            v=float(op.operation.params[0]);w=round(v/(np.pi/2))*(np.pi/2)
            if abs(v-w)>1e-12:raise ValueError('non-Clifford')
            candidate.data[i]=op.replace(operation=RZGate(w))
    return candidate
def local_search(src,sites):
    n=len(sites);old=locmetric(src,sites)
    directed=[[i,j] for i in range(n) for j in range(n) if i!=j and t.instruction_supported(operation_name='ecr',qargs=(sites[i],sites[j]))]
    edges=tuple(sorted({tuple(sorted(x)) for x in directed}))
    cap=min(old[0]-1,4)
    if cap<0:return None,old,dict(bank=[],reason='no search')
    seen,actions,counts=bank(n,edges,cap)
    target=Clifford(src);key=canonical(rows_of(target),n)
    if key not in seen:return None,old,dict(bank=counts,reason='no short equivalence')
    _,seq=seen[key]
    partial=QuantumCircuit(n)
    for j in seq:
        a,b,A,B,_=actions[j];rotate_pair(partial,a,b,A,B)
    partial_cl=Clifford(partial)
    residual=partial_cl.adjoint().compose(target)
    assert partial_cl.compose(residual)==target
    # Symplectic block-diagonal implies actual residual tensor product
    # of 1q Cliffords, with signs recovered by exact tableau.
    r=residual.tableau
    tail=QuantumCircuit(n)
    for i in range(n):
        for j in range(n):
            if i!=j:
                assert not np.any(r[np.ix_([i,i+n],[j,j+n])])
        one=np.array(r[np.ix_([i,i+n],[i,i+n,2*n])],dtype=bool)
        q=synth_clifford_full(Clifford(one))
        tail.compose(q,[i],inplace=True)
    partial.compose(tail,inplace=True)
    assert Clifford(partial)==target
    cand=normalize(transpile(partial,basis_gates=['ecr','rz','sx','x'],coupling_map=CouplingMap(directed),optimization_level=1,routing_method='none',initial_layout=list(range(n)),seed_transpiler=19))
    assert cand.num_qubits==n and Clifford(cand)==target
    m=locmetric(cand,sites)
    assert m[0]<=len(seq)
    assert all(t.instruction_supported(operation_name=op.operation.name,qargs=tuple(sites[cand.find_bit(q).index] for q in op.qubits)) for op in cand.data)
    accept=m[0]<old[0] and m[2]<=old[2]+1e-6
    return cand if accept else None,m,dict(bank=counts,length=len(seq),exact=True,reason='admitted' if accept else 'local duration regression')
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
        candidate,m,reason=local_search(src,sites)
        row=dict(sites=sites,old=old,new=m,accepted=candidate is not None,**reason)
        if candidate is not None:d.replace_block_with_op(block,candidate.to_instruction(),pos,cycle_check=True)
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
    for size,back in itertools.product((4,),(False,True)):
        cand,rows=rewrite(qc,size,back);before=metric(qc);after=metric(cand)
        admitted=(after['used_qubits']<=base['used_qubits'] and after['asap_duration_ns']<=base['asap_duration_ns']+1e-6 and after['idle_active_wire_ns']<=base['idle_active_wire_ns']+1e-6 and rank(after)<rank(before))
        row=dict(size=size,back=back,before=before,after=after,admitted=admitted,blocks=rows)
        recs.append(row)
        if admitted:qc=cand
        print(b,size,back,before['ecr'],after['ecr'],after['asap_duration_ns'],after['idle_active_wire_ns'],sum(x['accepted'] for x in rows),admitted,flush=True)
        with (out/f'quotient4-{b}.qpy').open('wb') as f:qpy.dump(qc,f)
        results[b]=dict(start=base,final=metric(qc),rows=recs)
        (out/'quotient4-results.json').write_text(json.dumps(results,indent=2)+'\n')
