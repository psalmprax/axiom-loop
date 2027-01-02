"""Offline R13 exact-Clifford resynthesis challenge.
Four frozen baseline binary/source pairs: 17-site incumbent-pair X/Z
and 18-site rot-13-0-0 X/Z. Replace only 2+ECR adjacent two-wire unitary
blocks by exact Clifford synthesis and direction-specific native lowering.
Fixed selection: fewer ECR, or equal ECR and fewer physical SX+X with
nonincreasing sum of durations; check exact full Clifford tableau before
replacement, target admission, census, global resource and independent
Aer ideal and deterministic Stim detector checks. Never promotes absent
strict resource/error admission; fresh heldout seed 5832179.
"""
from pathlib import Path
import math,sys,io,lzma,json
from collections import Counter
import numpy as np
from qiskit import QuantumCircuit,qpy,transpile
from qiskit.quantum_info import Clifford
from qiskit.synthesis import synth_clifford_full
from qiskit.transpiler import CouplingMap
from qiskit.converters import circuit_to_dag,dag_to_circuit
from qiskit.circuit.library import RZGate
from qiskit_aer import AerSimulator
import stim
from scipy.stats import beta
import snapshot as snap
from routed_stim import convert
from hardware import decoder
r13=Path(snap.HERE.parent/'r13/binaries')
out=Path(sys.argv[1])
t=snap.build_target()
ideal_sim=AerSimulator(method='stabilizer',max_parallel_threads=1)
def read(arm,b):
    qc,=qpy.load(io.BytesIO(lzma.decompress((r13/f'{arm}-{b}.qpy.xz').read_bytes())))
    src=stim.Circuit((r13/f'{arm}-{b}.stim').read_text())
    return qc,src
def metric(qc):
    assert snap.check_target(qc,t)
    return dict(ecr=int(qc.count_ops().get("ecr",0)),sx_x=int(sum(qc.count_ops().get(x,0) for x in ('sx','x'))),depth=qc.depth(),**snap.timed_idle(qc,False)[1])
def localmetric(qc,sites):
    count=qc.count_ops()
    ns=sum(snap.GATES[(op.operation.name,tuple(sites[qc.find_bit(q).index] for q in op.qubits))]['gate_length'] for op in qc.data)
    return (int(count.get('ecr',0)),int(count.get('sx',0)+count.get('x',0)),ns)
def rewrite(qc):
    dag=circuit_to_dag(qc)
    from qiskit.transpiler.passes import CollectMultiQBlocks
    p=CollectMultiQBlocks(max_block_size=3)
    p.run(dag);blocks=p.property_set['block_list']
    records=[]
    for block in blocks:
        ec=sum(n.name=='ecr' for n in block)
        if ec<2:continue
        wires=sorted(set(q for n in block for q in n.qargs),key=lambda q:dag.find_bit(q).index)
        if len(wires) not in (2,3):continue
        positions={q:i for i,q in enumerate(wires)}
        sites=[dag.find_bit(q).index for q in wires]
        src=QuantumCircuit(len(wires))
        for n in block:src.append(n.op,[positions[q] for q in n.qargs])
        old=localmetric(src,sites)
        exact=Clifford(src)
        synthesized=synth_clifford_full(exact)
        cm=CouplingMap([[i,j] for i in range(len(wires)) for j in range(len(wires)) if i!=j if ('ecr',(sites[i],sites[j])) in snap.GATES and t.instruction_supported(operation_name='ecr',qargs=(sites[i],sites[j]))])
        # Exact bridge expansion for a nonlocal CX between 3-qubit endpoints.
        if len(wires)==3:
            bridged=QuantumCircuit(3)
            for op in synthesized.data:
                ids=[synthesized.find_bit(q).index for q in op.qubits]
                if op.operation.name=='cx' and not (tuple(ids) in cm.get_edges() or tuple(ids[::-1]) in cm.get_edges()):
                    a,c=ids;m=3-a-c
                    bridged.cx(a,m);bridged.cx(m,c);bridged.cx(a,m);bridged.cx(m,c)
                else:bridged.append(op.operation,ids)
            synthesized=bridged
        candidate=transpile(synthesized,basis_gates=['ecr','rz','sx','x'],coupling_map=cm,optimization_level=1,routing_method='none',initial_layout=list(range(len(wires))),seed_transpiler=19)
        assert candidate.num_qubits==len(wires)
        for i,op in enumerate(candidate.data):
            if op.operation.name=='rz':
                v=float(op.operation.params[0]);w=round(v/(np.pi/2))*(np.pi/2)
                if abs(v-w)>1e-12:raise ValueError('non-Clifford')
                candidate.data[i]=op.replace(operation=RZGate(w))
            assert t.instruction_supported(operation_name=op.operation.name,qargs=tuple(sites[candidate.find_bit(q).index] for q in op.qubits))
        assert Clifford(candidate)==exact
        new=localmetric(candidate,sites)
        admitted=new[2]<=old[2]+1e-6 and (new[0]<old[0] or new[0]==old[0] and new[1]<old[1])
        records.append(dict(sites=sites,old=old,new=new,exact=True,admitted=admitted))
        if admitted:dag.replace_block_with_op(block,candidate.to_instruction(),positions,cycle_check=True)
    # Decompose wrapper only; native gates must not be decomposed.
    rewritten=dag_to_circuit(dag)
    names=list({op.operation.name for op in rewritten.data if op.operation.name not in {'rz','sx','x','ecr','measure','reset','barrier','id'}})
    if names:rewritten=rewritten.decompose(gates_to_decompose=names)
    assert snap.check_target(rewritten,t)
    assert rewritten.num_clbits==qc.num_clbits==rewritten.count_ops()['measure']
    return rewritten,records
def correlated(c):
    ans=stim.Circuit()
    for op in c.flattened():
        ans.append(op)
        if op.name=='CX':
            ts=op.targets_copy()
            for a,b in zip(ts[::2],ts[1::2]):
                ans.append("CORRELATED_ERROR",[stim.target_z(a.value),stim.target_z(b.value)],.0005)
    return ans
def evaluate(qc,src,b):
    r=snap.audit_counts(src,ideal_sim.run(qc,shots=4096,seed_simulator=137251+int(b=='z')).result().get_counts())
    assert r['raw_syndrome_shots']==r['raw_observable_flips']==0
    c=convert(qc,src); assert c.without_noise().detector_error_model().num_detectors==src.num_detectors
    det,obs=c.without_noise().compile_detector_sampler(seed=82179).sample(4096,separate_observables=True)
    assert not np.any(det) and not np.any(obs)
    m=decoder(src);ans=dict(ideal=r)
    for k,case in [('nominal',c),('synthetic_zz',correlated(c))]:
        n=65536;f=0
        sampler=case.compile_detector_sampler(seed=6946213+100*int(b=='z')+int(k=='synthetic_zz'))
        for _ in range(16):
            de,ob=sampler.sample(4096,separate_observables=True)
            f+=int(np.count_nonzero(np.any(m.decode_batch(de)!=ob,axis=1)))
        # Simultaneous one-sided Bonferroni for all eight stratum comparisons
        alpha=.05/16
        ans[k]=dict(shots=n,failures=f,rate=f/n,lower=(float(beta.ppf(alpha,f,n-f+1)) if f else 0.),upper=(float(beta.ppf(1-alpha,f+1,n-f)) if f<n else 1.))
    return ans
results={}
for arm in ('incumbent-pair','rot-13-0-0'):
    for b in 'xz':
        qc,src=read(arm,b)
        with (out/f'{arm}-{b}-exact.qpy').open('rb') as f:qc,=qpy.load(f)
        base=metric(qc);r=dict(baseline=base)
        try:
            new,records=rewrite(qc);nm=metric(new)
            r.update(candidate=nm,blocks=records,baseline_noise=evaluate(qc,src,b),candidate_noise=evaluate(new,src,b))
            with (out/f'{arm}-{b}-exact3.qpy').open('wb') as f:qpy.dump(new,f)
        except Exception as e:
            r.update(refused=str(e))
        results[arm+'-'+b]=r;print(arm,b,json.dumps(r),flush=True)
        (out/'r13-exact3-results.json').write_text(json.dumps(results,indent=2)+'\n')
