"""Export the certified DQI-derived arithmetic primitive and independently
simulate the binary with the competition simulator. Not a complete submission.
"""
from pathlib import Path
import argparse,json,hashlib
from .model import Circuit
from .real_tensor import tensor_from_invariants,typed_certificate
from .controller import atomic

def run(result,relations,output):
    import numpy as np,kickmix as km
    p=Path(output);p.mkdir(parents=True,exist_ok=True)
    data=json.loads(Path(result).read_text());c=Circuit.from_data(data['best'])
    T,pivots=tensor_from_invariants(json.loads(Path(relations).read_text()))
    cert=typed_certificate(c,T)
    lines=[]
    for i,name in enumerate(('left','right','accumulator')):
        lines.extend(f'APPEND_TO_REGISTER q{q} r{i}' for q in range(12*i,12*(i+1)))
        lines.append(f'REGISTER r{i} "{name}"')
    lines.extend(' '.join((g[0],*(f'q{q}' for q in g[1:]))) for g in c.gates)
    kmx=p/'gf4096-dqi-kernel.kmx';kmx.write_text('\n'.join(lines)+'\n')
    circ=km.Circuit.from_file(str(kmx),format='kmx')
    kmb=p/'gf4096-dqi-kernel.kmb';circ.to_file(str(kmb),format='kmb')
    q=km.Circuit.from_file(str(kmb),format='kmb')
    assert q.num_qubits==36
    results=[]
    for seed in (4813,91241,145721):
        rng=np.random.default_rng(seed);B=8192
        a,b,t=(rng.integers(0,4096,B,dtype=np.int64) for _ in range(3));out=t.copy()
        for i in range(12):
            for j in range(12):
                out^=(((a>>i)&1)&((b>>j)&1))*T[i][j]
        sim=km.Simulator(batch_size=B,seed=seed,counting_operations=True);sim.use_same_registers_as(q)
        for i,v in enumerate((a,b,t)):sim.write_across_shots(km.array([km.q(j) for j in range(12*i,12*i+12)]),((v[None,:]>>np.arange(12)[:,None])&1).astype(bool))
        sim.do(q);mismatches=0
        for i,v in enumerate((a,b,out)):
            got=sim.read_across_shots(km.array([km.q(j) for j in range(12*i,12*i+12)]))
            mismatches+=np.count_nonzero(np.any(got!=((v[None,:]>>np.arange(12)[:,None])&1).astype(bool),axis=0))
        phase=int(np.count_nonzero(sim.read_phase_flipped_across_shots()))
        tf=sim.operation_statistics().num_toffoli_like/B
        assert not mismatches and not phase and tf==42
        results.append(dict(seed=seed,shots=B,value_mismatches=int(mismatches),phase_mismatches=phase,mean_toffoli=tf))
    receipt=dict(scope='DQI nonlinear invariant primitive',qubits=36,gate_count=len(q),kmb_sha256=hashlib.sha256(kmb.read_bytes()).hexdigest(),
                 certificate=cert,kickmix=results)
    atomic(p/'kernel-verification.json',receipt);print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('result');a.add_argument('relations');a.add_argument('output');x=a.parse_args();run(x.result,x.relations,x.output)
