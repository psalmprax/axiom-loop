"""Independent 102,400-shot archived-panel replay of the R6 full 889Q Cost58 candidate.
Reads only authorized native simulator/verifier and exact prior receipt. No submission.
"""
import argparse,hashlib,json,sys,time,zipfile
from pathlib import Path
import numpy as np
CAND='66927a3a273f74a9ae43ee24be2f00cc3547c25e9c6b34644fe401d78c192f7b'
PRIOR='90576c7f55b5f2a596c3e5ad83e3414489e1e62407e627195f29603d05c97cac'
KICK='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
OFF='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
def sha(p):
    with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(a):return hashlib.sha256(np.packbits(np.asarray(a).reshape(-1)).tobytes()).hexdigest()
def run(assets,candidate,out):
    assert sha(candidate)==CAND
    sys.path[:0]=[str(assets/'contest/contest/kickmix'),str(assets/'contest/contest/verifiers')]
    import kickmix as km
    from dqi import verify_submission_dqi as off
    assert sha(km.__file__)==KICK and sha(off.__file__)==OFF
    archive=assets/'components/AXIOM-R13-Cost58-Fourier-Arithmetic-Evidence.zip'
    with zipfile.ZipFile(archive)as z:
        raw=z.read('fourier10-301230114500-receipt.json');arch=json.loads(raw)
    assert arch['circuit_sha256']==PRIOR and arch['native_sha256']==KICK and arch['verifier_sha256']==OFF and arch['total_shots']==102400 and len(arch['batches'])==50
    circuit=km.Circuit.from_file(str(candidate),format='kmb')
    assert circuit.num_qubits==889 and len(circuit)==49659761 and circuit.operation_statistics().num_toffoli_like==334710
    spec=off.ProblemSpecDQI.benchmark_instance(num_shots=4096);p=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2;tables=off.FieldTables(km.GF2Field(spec.degree));q,m,a=off.validate_registers(circuit,spec);q=km.array(q);m=km.array(m)
    rows=[]
    for i,old in enumerate(arch['batches']):
        n=old['shots'];assert old['batch']==i and n==2048
        s,b,y=off.sample_shots(spec,tables,np.random.default_rng(old['input_rng']),n,p);qi=off.to_bits(s,12);bi=off.to_bits(b,12)
        sim=km.Simulator(batch_size=n,debug_print=False,counting_operations=True,seed=old['sim_seed']);sim.use_same_registers_as(circuit);sim.write_across_shots(q,qi);sim.write_across_shots(m,bi)
        start=time.perf_counter_ns();sim.do(circuit);elapsed=time.perf_counter_ns()-start
        qo=sim.read_across_shots(q);ao=sim.read_across_shots(a);mo=sim.read_across_shots(m);phase=sim.read_phase_flipped_across_shots()
        badq=(qo^qi).any(axis=0);bada=ao.any(axis=0);badb=(mo^bi).any(axis=0);bad=badq|bada;phaseerr=phase^y;stats=sim.operation_statistics()
        row={'batch':i,'shots':n,'input_rng':old['input_rng'],'sim_seed':old['sim_seed'],'value_errors':int(bad.sum()),'raw_phase_errors':int(phaseerr.sum()),'exclusive_phase_errors':int((phaseerr&~bad).sum()),'mask_errors':int(badb.sum()),'ancilla_errors':int(bada.sum()),'active_T_total':int(stats.num_toffoli_like),'value_error_indices':np.flatnonzero(bad).tolist(),'raw_phase_error_indices':np.flatnonzero(phaseerr).tolist(),'mask_error_indices':np.flatnonzero(badb).tolist(),'input_digest':digest(qi),'mask_digest':digest(mo),'phase_digest':digest(phase),'output_digest':digest(qo),'ancilla_digest':digest(ao),'active_instruction_total':int(stats.num_instructions),'native_ns':elapsed}
        for k in ('value_errors','raw_phase_errors','exclusive_phase_errors','mask_errors','ancilla_errors','active_T_total','value_error_indices','raw_phase_error_indices','mask_error_indices'):
            if row[k]!=old[k]:raise AssertionError((i,k,row[k],old[k]))
        rows.append(row);print(i+1,50,row['active_T_total'],row['native_ns']//1000000,flush=True)
        partial=out.with_suffix('.partial.json');partial.write_text(json.dumps({'batches':rows},sort_keys=True));del sim
    failures=sum(r['value_errors']+r['exclusive_phase_errors']for r in rows);total=sum(r['active_T_total']for r in rows);n=sum(r['shots']for r in rows)
    eps=off.clopper_pearson_upper_bound(failures,n,log2_delta=off.DEFAULT_LOG2_DELTA);score=off.repetition_overhead(eps)*889**2*(total/n)
    assert n==102400 and total==34220555621 and failures==arch['official_failure_count']==0 and abs(score-arch['partial_core_score'])<0.01
    result={'passed':True,'scope':'Complete R6 Cost58 archived official-sampler native-core 102400-shot replay, not official full CLI or leaderboard submission. Error vectors and active T matched all 50 archived batches. Archived receipt does not contain output digests; fresh candidate output digests retained.','candidate_sha256':CAND,'prior_circuit_sha256':PRIOR,'native_sha256':KICK,'verifier_sha256':OFF,'archived_receipt_sha256':hashlib.sha256(raw).hexdigest(),'width':889,'static_T_like':334710,'instructions':49659761,'total_shots':n,'official_failure_count':failures,'active_T_total':total,'active_instruction_total':sum(r['active_instruction_total']for r in rows),'partial_core_score_decimal':format(score,'.12f'),'batches':rows}
    out.write_text(json.dumps(result,sort_keys=True,indent=2));partial.unlink();return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('assets',type=Path);p.add_argument('candidate',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.assets.resolve(),a.candidate.resolve(),a.out.resolve())
