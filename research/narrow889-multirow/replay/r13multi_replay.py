"""Replays frozen 889Q decoder on the official sampler and exact native simulator.
Matched panels and fresh full-budget core are separate. No hosted submission."""
import hashlib,sys,json,time,concurrent.futures,multiprocessing as mp
from pathlib import Path
import numpy as np
P=Path(__file__).parent
sys.path[:0]=[str(P/'contest/kickmix'),str(P/'contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
raw=P/'r13multi.kmb'
h='0323d463dde56f7213a1ef462ea15a02943814d2a8736347a993042d6b3e6606'
assert sha(raw)==h
assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
c=km.Circuit.from_file(str(raw),format='kmb')
assert c.num_qubits==889 and len(c)==55505510 and c.operation_statistics().num_toffoli_like==334768
spec=off.ProblemSpecDQI.benchmark_instance(num_shots=4096)
p=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
tables=off.FieldTables(km.GF2Field(spec.degree))
q,m,a=off.validate_registers(c,spec);q=km.array(q);m=km.array(m)
def run(t):
 seed,i,rg,rs=t
 s,b,y=off.sample_shots(spec,tables,np.random.default_rng(rg),2048,p)
 sim=km.Simulator(batch_size=2048,debug_print=False,counting_operations=True,seed=rs);sim.use_same_registers_as(c)
 qi=off.to_bits(s,12);bi=off.to_bits(b,12)
 sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t0=time.perf_counter();sim.do(c)
 badq=(sim.read_across_shots(q)^qi).any(axis=0);bada=sim.read_across_shots(a).any(axis=0);badb=(sim.read_across_shots(m)^bi).any(axis=0);phase=sim.read_phase_flipped_across_shots()^y
 bad=badq|bada
 row={'seed':seed,'batch':i,'shots':2048,'input_rng':rg,'sim_seed':rs,'value_errors':int(bad.sum()),'raw_phase_errors':int(phase.sum()),'exclusive_phase_errors':int((phase&~bad).sum()),'mask_errors':int(badb.sum()),'ancilla_errors':int(bada.sum()),'active_T_total':int(sim.operation_statistics().num_toffoli_like),'native_seconds':time.perf_counter()-t0,'value_error_indices':np.flatnonzero(bad).tolist(),'raw_phase_error_indices':np.flatnonzero(phase).tolist(),'mask_error_indices':np.flatnonzero(badb).tolist()}
 return row
def panel(seed,nb,workers):
 ss=np.random.SeedSequence(seed,pool_size=8).generate_state(8*nb,dtype=np.uint64).reshape(-1,2,4)
 tasks=[(seed,i,*[int.from_bytes(z,'little')for z in ss[i]]) for i in range(nb)]
 rows=[]
 with concurrent.futures.ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('fork')) as pool:
  for row in pool.map(run,tasks):
   rows.append(row); print(json.dumps(row),flush=True)
   (P/f'r13multi-{seed}-progress.json').write_text(json.dumps(rows,indent=2))
 total=sum(r['shots']for r in rows);fail=sum(r['value_errors']+r['exclusive_phase_errors']for r in rows)
 eps=off.clopper_pearson_upper_bound(fail,total,log2_delta=off.DEFAULT_LOG2_DELTA)
 meanT=sum(r['active_T_total']for r in rows)/total
 out={'scope':'official sampler and native simulator with explicit panel seed, not hosted score or full CLI, separate reaction depth','seed_sequence':seed,'circuit_sha256':h,'native_sha256':sha(km.__file__),'verifier_sha256':sha(off.__file__),'width':c.num_qubits,'static_T':int(c.operation_statistics().num_toffoli_like),'instructions':len(c),'batches':rows,'total_shots':total,'official_failure_count':fail,'mask_error_count':sum(r['mask_errors']for r in rows),'effective_error':float(eps),'pass':bool(eps<1/16),'mean_active_T':meanT,'partial_core_score':float(off.repetition_overhead(eps)*c.num_qubits**2*meanT) if eps<1/16 else None}
 (P/f'r13multi-{seed}-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
 print('FINISHED',seed,total,fail,out['partial_core_score'],flush=True)
if __name__=='__main__':
 if sys.argv[1]=='matched':
  panel(39004537,2,2);panel(301230112743,2,2)
 elif sys.argv[1]=='full':
  panel(301230114500,50,int(sys.argv[2]))
