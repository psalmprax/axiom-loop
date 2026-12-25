"""Paired inverse-square-root KMB simulation after exact local rewrites.
Not official full-shot verification or a competition-score improvement.
"""
import argparse,json,hashlib
from pathlib import Path
from .official_gate import sha
from .controller import atomic

def run(source,kmx,dest,receipt):
    import numpy as np,kickmix as km
    from invsqrt import verify_submission_invsqrt as v
    source=Path(source);kmx=Path(kmx);dest=Path(dest)
    ref=km.Circuit.from_file(str(source),format='kmb')
    q=km.Circuit.from_file(str(kmx),format='kmx');q.to_file(str(dest),format='kmb')
    cand=km.Circuit.from_file(str(dest),format='kmb')
    spec=v.ProblemSpecInvSqrt.for_n_p(10);B=8192;res=[]
    assert ref.num_qubits==cand.num_qubits
    for seed in (4813,91241,145721):
        rng=np.random.default_rng(seed);xs=rng.integers(1,spec.max_x+1,B,dtype=np.uint64)
        xs[:16]=[1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,spec.max_x]
        vals=[]
        for c in (ref,cand):
            q,scratch=v.validate_registers(c,spec)
            sim=km.Simulator(batch_size=B,seed=seed,counting_operations=True);sim.use_same_registers_as(c)
            sim.write_across_shots(q,v.to_bits(xs,spec.width));sim.do(c)
            vx=v.from_bits(sim.read_across_shots(q));junk=sim.read_across_shots(scratch)
            phase=np.array([v.half_turns_to_units(sim.read_shot_phase(i)) for i in range(B)],dtype=np.uint64)
            assert np.array_equal(vx,xs) and not junk.any()
            vals.append((vx,phase,sim.operation_statistics().num_toffoli_like))
        mismatch=int(np.count_nonzero(vals[0][1]!=vals[1][1]));assert mismatch==0 and vals[0][2]==vals[1][2]
        res.append(dict(seed=seed,shots=B,phase_mismatches=mismatch,value_mismatches=0,mean_toffoli=vals[1][2]/B))
    result=dict(scope='paired transfer candidate; not official full verification',source_sha256=sha(source),candidate_sha256=sha(dest),qubits=cand.num_qubits,
                source_ops=len(ref),candidate_ops=len(cand),source_reaction_depth=ref.reaction_depth(),candidate_reaction_depth=cand.reaction_depth(),samples=res)
    atomic(receipt,result);print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('kmx');p.add_argument('dest');p.add_argument('receipt');a=p.parse_args();run(a.source,a.kmx,a.dest,a.receipt)
