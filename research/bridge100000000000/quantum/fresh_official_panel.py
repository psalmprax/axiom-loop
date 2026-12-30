"""Fresh independently preselected official sampler/core replay. Not full official CLI or hosted score."""
import hashlib,sys,json,time
from pathlib import Path
import numpy as np
P=Path(__file__).parent
sys.path[:0]=[str(P/'contest/kickmix'),str(P/'contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
label=sys.argv[1]
known={'geo':('b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09',161250044),'bridge':('817e7444ee34985cc4ff65a7813fa8b4b5c1353435be1a239d072a0ed9aede1d',161383324)}
h,n=known[label];raw=P/f'{label}.kmb';assert sha(raw)==h
assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
# Preselected before any output; same independent input and recovery RNGs for both circuits.
seed=301230112743
spec=off.ProblemSpecDQI.benchmark_instance(num_shots=4096)
p=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
tables=off.FieldTables(km.GF2Field(spec.degree))
ss=np.random.SeedSequence(seed,pool_size=8).generate_state(16,dtype=np.uint64).reshape(-1,2,4)
c=km.Circuit.from_file(str(raw),format='kmb')
q,m,a=off.validate_registers(c,spec);q=km.array(q);m=km.array(m)
assert c.num_qubits==900 and len(c)==n and c.operation_statistics().num_toffoli_like==317207
rows=[]
for i in range(2):
 rg,rs=[int.from_bytes(z,'little')for z in ss[i]]
 s,b,y=off.sample_shots(spec,tables,np.random.default_rng(rg),2048,p)
 sim=km.Simulator(batch_size=2048,debug_print=False,counting_operations=True,seed=rs);sim.use_same_registers_as(c)
 qi=off.to_bits(s,12);bi=off.to_bits(b,12)
 sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t=time.perf_counter();sim.do(c)
 badq=(sim.read_across_shots(q)^qi).any(axis=0);bada=sim.read_across_shots(a).any(axis=0);badb=(sim.read_across_shots(m)^bi).any(axis=0);phase=sim.read_phase_flipped_across_shots()^y
 bad=badq|bada
 row={'shots':2048,'input_rng':rg,'sim_seed':rs,'value_errors':int(bad.sum()),'raw_phase_errors':int(phase.sum()),'exclusive_phase_errors':int((phase&~bad).sum()),'mask_errors':int(badb.sum()),'ancilla_errors':int(bada.sum()),'active_T_total':int(sim.operation_statistics().num_toffoli_like),'native_seconds':time.perf_counter()-t,'value_error_indices':np.flatnonzero(bad).tolist(),'raw_phase_error_indices':np.flatnonzero(phase).tolist(),'mask_error_indices':np.flatnonzero(badb).tolist()}
 rows.append(row);print(label,row,flush=True)
 total=sum(r['shots']for r in rows);fail=sum(r['value_errors']+r['exclusive_phase_errors']for r in rows)
 # Record official formula for the partial matched-distribution sample; not hosted score.
 eps=off.clopper_pearson_upper_bound(fail,total,log2_delta=off.DEFAULT_LOG2_DELTA)
 meanT=sum(r['active_T_total']for r in rows)/total
 out={'scope':'fresh preselected matched sampler and native simulator, 4096 per decoder, official-core statistical estimate, not full official CLI/leaderboard','seed_sequence':seed,'circuit_sha256':h,'native_sha256':sha(km.__file__),'verifier_sha256':sha(off.__file__),'width':c.num_qubits,'static_T':int(c.operation_statistics().num_toffoli_like),'instructions':len(c),'batches':rows,'total_shots':total,'official_failure_count':fail,'effective_error':float(eps),'pass':bool(eps<1/16),'partial_core_score':float(off.repetition_overhead(eps)*c.num_qubits**2*meanT) if eps<1/16 else None}
 (P/f'{label}-fresh-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print(label,'finished',out['total_shots'],out['official_failure_count'],out['partial_core_score'],flush=True)
