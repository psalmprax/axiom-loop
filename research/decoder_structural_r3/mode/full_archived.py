"""Candidate-only exact archived-input Cost58 official-core replay; no leaderboard submission."""
import argparse,hashlib,json,sys,time,multiprocessing as mp
from pathlib import Path
import numpy as np
D=Path(__file__).parent;R=D.parent
sys.path[:0]=[str(R/'assets/contest/kickmix'),str(R/'assets/contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
KICK='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e';OFF='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(a):return hashlib.sha256(np.packbits(np.asarray(a).reshape(-1)).tobytes()).hexdigest()
TASK=None
def worker(i):return TASK(i)
def main():
 global TASK
 p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=2);args=p.parse_args()
 assert sha(km.__file__)==KICK and sha(off.__file__)==OFF
 build=json.loads(args.build.read_text());assert sha(args.candidate)==build['candidate_sha256']
 prior=R/'assets/nexus/repository/runs/nexus-r6/cost58-full-replay.json';arch=json.loads(prior.read_text());assert arch['candidate_sha256']=='66927a3a273f74a9ae43ee24be2f00cc3547c25e9c6b34644fe401d78c192f7b' and arch['native_sha256']==KICK and arch['verifier_sha256']==OFF and arch['total_shots']==102400 and len(arch['batches'])==50
 circuit=km.Circuit.from_file(str(args.candidate),format='kmb');assert circuit.num_qubits==889 and len(circuit)==build['candidate_ops'] and circuit.operation_statistics().num_toffoli_like==build['static_T_like']
 spec=off.ProblemSpecDQI.benchmark_instance(num_shots=4096);pr=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2;tables=off.FieldTables(km.GF2Field(spec.degree));q,m,a=map(km.array,off.validate_registers(circuit,spec));rows=[]
 def task(i):
  old=arch['batches'][i];n=old['shots'];assert old['batch']==i and n==2048
  s,b,y=off.sample_shots(spec,tables,np.random.default_rng(old['input_rng']),n,pr);qi=off.to_bits(s,12);bi=off.to_bits(b,12);assert digest(qi)==old['input_digest'] and digest(bi)==old['mask_digest']
  sim=km.Simulator(batch_size=n,debug_print=False,counting_operations=True,seed=old['sim_seed']);sim.use_same_registers_as(circuit);sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t=time.perf_counter_ns();sim.do(circuit);elapsed=time.perf_counter_ns()-t
  qo,ao,mo,phase=sim.read_across_shots(q),sim.read_across_shots(a),sim.read_across_shots(m),sim.read_phase_flipped_across_shots();badq=(qo^qi).any(axis=0);bada=ao.any(axis=0);badb=(mo^bi).any(axis=0);bad=badq|bada;phaseerr=phase^y;stats=sim.operation_statistics()
  row={'batch':i,'shots':n,'input_rng':old['input_rng'],'sim_seed':old['sim_seed'],'value_errors':int(bad.sum()),'raw_phase_errors':int(phaseerr.sum()),'exclusive_phase_errors':int((phaseerr&~bad).sum()),'mask_errors':int(badb.sum()),'ancilla_errors':int(bada.sum()),'active_T_total':int(stats.num_toffoli_like),'value_error_indices':np.flatnonzero(bad).tolist(),'raw_phase_error_indices':np.flatnonzero(phaseerr).tolist(),'mask_error_indices':np.flatnonzero(badb).tolist(),'input_digest':digest(qi),'mask_digest':digest(mo),'phase_digest':digest(phase),'output_digest':digest(qo),'ancilla_digest':digest(ao),'active_instruction_total':int(stats.num_instructions),'native_ns':elapsed,'prior_T':old['active_T_total'],'prior_phase_digest':old['phase_digest']}
  return row
 TASK=task
 def save():
  failures=sum(r['value_errors']+r['exclusive_phase_errors']for r in rows);total=sum(r['active_T_total']for r in rows);n=sum(r['shots']for r in rows);eps=off.clopper_pearson_upper_bound(failures,n,log2_delta=off.DEFAULT_LOG2_DELTA);score=off.repetition_overhead(eps)*889**2*(total/n) if eps<1/16 else None
  result={'passed':n==102400 and failures==0 and not any(r['mask_errors']for r in rows),'scope':'complete candidate replay of exact archived Cost58 102400-shot original native-core samples; all input digests checked; not official full CLI or leaderboard','candidate_sha256':build['candidate_sha256'],'prior_circuit_sha256':arch['candidate_sha256'],'native_sha256':KICK,'verifier_sha256':OFF,'archived_receipt_sha256':sha(prior),'width':889,'static_T_like':build['static_T_like'],'instructions':build['candidate_ops'],'total_shots':n,'official_failure_count':failures,'active_T_total':total,'prior_active_T_total':sum(r['prior_T']for r in rows),'active_instruction_total':sum(r['active_instruction_total']for r in rows),'partial_core_score_decimal':format(score,'.12f')if score is not None else None,'same_all_output_digests':all(r['phase_digest']==r['prior_phase_digest'] and r['output_digest']==arch['batches'][r['batch']]['output_digest'] and r['mask_digest']==arch['batches'][r['batch']]['mask_digest'] and r['ancilla_digest']==arch['batches'][r['batch']]['ancilla_digest']for r in rows),'batches':rows};args.out.write_text(json.dumps(result,sort_keys=True,indent=2));return result
 def accept(row):
  rows.append(row);rows.sort(key=lambda x:x['batch']);r=save();print(row['batch'],r['total_shots'],'T saved',row['prior_T']-row['active_T_total'],'errors',row['value_errors'],row['exclusive_phase_errors'],row['mask_errors'],'seconds',round(row['native_ns']/1e9,2),flush=True);return r
 if args.workers>1:
  with mp.get_context('fork').Pool(args.workers)as pool:
   for row in pool.imap_unordered(worker,range(50),chunksize=1):r=accept(row)
 else:
  for i in range(50):r=accept(task(i))
 return 0 if r['passed']else 2
if __name__=='__main__':raise SystemExit(main())
