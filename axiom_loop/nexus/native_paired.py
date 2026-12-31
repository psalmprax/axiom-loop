"""Actual paired official sampler+native simulator, same input and HMR seeds."""
from pathlib import Path
import sys,json,time,hashlib
import numpy as np
A=Path(sys.argv[1]).resolve();tag=sys.argv[2];out=Path(sys.argv[3]).resolve()
P=out.parent
sys.path[:0]=[str(A/'contest/contest/kickmix'),str(A/'contest/contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
def sha(p):
    with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
build=json.loads((P/f'{tag}-build.json').read_text())
src=A/'f1cost52.kmb'if tag=='cost52'else P/'cost58-prior/f1cost52-fourier10.kmb'
candidate=P/f'{tag}-cancelled.kmb'
assert sha(src)==build['source_sha256'] and sha(candidate)==build['candidate_sha256']
circuits=[km.Circuit.from_file(str(p),format='kmb')for p in (src,candidate)]
assert all(c.num_qubits==889 for c in circuits)
assert len(circuits[0])==build['old_instructions']and len(circuits[1])==build['candidate_instructions']
assert all(c.operation_statistics().num_toffoli_like==build['static_T_like']for c in circuits)
spec=off.ProblemSpecDQI.benchmark_instance(num_shots=4096)
p=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
tables=off.FieldTables(km.GF2Field(spec.degree));regs=[off.validate_registers(c,spec)for c in circuits]
def digest(a):
    return hashlib.sha256(np.packbits(np.asarray(a).reshape(-1)).tobytes()).hexdigest()
def run(c,reg,qi,bi,y,seed):
    q,m,a=reg;q=km.array(q);m=km.array(m)
    sim=km.Simulator(batch_size=qi.shape[1],debug_print=False,counting_operations=True,seed=seed);sim.use_same_registers_as(c)
    sim.write_across_shots(q,qi);sim.write_across_shots(m,bi)
    t0=time.perf_counter();sim.do(c);elapsed=time.perf_counter()-t0
    qo=sim.read_across_shots(q);ao=sim.read_across_shots(a);mo=sim.read_across_shots(m);phase=sim.read_phase_flipped_across_shots()
    badq=(qo^qi).any(axis=0);bada=ao.any(axis=0);badb=(mo^bi).any(axis=0);bad=badq|bada;phaseerr=phase^y;s=sim.operation_statistics()
    return {'value_errors':int(bad.sum()),'raw_phase_errors':int(phaseerr.sum()),'exclusive_phase_errors':int((phaseerr&~bad).sum()),
            'mask_errors':int(badb.sum()),'ancilla_errors':int(bada.sum()),'active_T_total':int(s.num_toffoli_like),
            'active_instruction_total':int(s.num_instructions),'native_ms':round(elapsed*1000),
            'value_digest':digest(qo),'ancilla_digest':digest(ao),'mask_digest':digest(mo),'phase_digest':digest(phase),
            'value_error_indices':np.flatnonzero(bad).tolist(),'raw_phase_error_indices':np.flatnonzero(phaseerr).tolist(),'mask_error_indices':np.flatnonzero(badb).tolist()}
def panel(seed,nb,label):
    seq=np.random.SeedSequence(seed,pool_size=8).generate_state(8*nb,dtype=np.uint64).reshape(-1,2,4)
    rows=[]
    for i in range(nb):
        rg,rs=[int.from_bytes(z,'little')for z in seq[i]]
        s,b,y=off.sample_shots(spec,tables,np.random.default_rng(rg),2048,p);qi=off.to_bits(s,12);bi=off.to_bits(b,12)
        # small alternating execution order mitigates thermal/systematic bias
        order=[0,1]if i%2==0 else[1,0];v={}
        for j in order:v[j]=run(circuits[j],regs[j],qi,bi,y,rs)
        left,right=v[0],v[1]
        keys=['value_errors','raw_phase_errors','exclusive_phase_errors','mask_errors','ancilla_errors','active_T_total','value_digest','ancilla_digest','mask_digest','phase_digest','value_error_indices','raw_phase_error_indices','mask_error_indices']
        assert all(left[k]==right[k]for k in keys),(tag,seed,i,left,right)
        row={'seed_sequence':seed,'batch':i,'shots':2048,'input_rng':rg,'sim_seed':rs,'input_digest':digest(qi),'input_mask_digest':digest(bi),'expected_phase_digest':digest(y),'source':left,'candidate':right,'equal_outputs':True}
        rows.append(row);print(label,i,left['active_instruction_total'],right['active_instruction_total'],left['native_ms'],right['native_ms'],flush=True)
    total=2048*nb;fail=sum(r['source']['value_errors']+r['source']['exclusive_phase_errors']for r in rows)
    eps=off.clopper_pearson_upper_bound(fail,total,log2_delta=off.DEFAULT_LOG2_DELTA)
    sumT=sum(r['source']['active_T_total']for r in rows)
    meanT=sumT/total
    score=off.repetition_overhead(eps)*889**2*meanT if eps<1/16 else None
    return {'label':label,'seed_sequence':seed,'shots_each':total,'matched_native_executions':2*total,'failure_count_each':fail,
            'mask_errors_each':sum(r['source']['mask_errors']for r in rows),'active_T_total_each':sumT,
            'source_active_instructions':sum(r['source']['active_instruction_total']for r in rows),
            'candidate_active_instructions':sum(r['candidate']['active_instruction_total']for r in rows),
            'same_panel_partial_core_score_decimal':None if score is None else format(score,'.12f'),
            'effective_error_decimal':format(float(eps),'.12f'),'source_native_ms':sum(r['source']['native_ms']for r in rows),
            'candidate_native_ms':sum(r['candidate']['native_ms']for r in rows),'batches':rows}
matched=panel(301230114500,2,'first_two_archived_official_seed_batches')
fresh=panel(20261231131507,2,'fresh_official_sampler_seed')
result={'scope':'actual original official sampler and compact native simulator, exact paired input/HMR seeds; no full CLI/leaderboard claim',
        'tag':tag,'source_sha256':build['source_sha256'],'candidate_sha256':build['candidate_sha256'],
        'native_sha256':sha(km.__file__),'verifier_sha256':sha(off.__file__),'width':889,'static_T_like':build['static_T_like'],
        'panels':[matched,fresh],'all_output_digests_and_active_T_equal':True}
out.write_text(json.dumps(result,sort_keys=True,indent=2));print('COMPLETED',tag,flush=True)
