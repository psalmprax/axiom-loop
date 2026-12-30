"""Actual frozen Swarm100 verification only; no new compiled circuit."""
import hashlib,sys,json,time
from pathlib import Path
import numpy as np
P=Path(__file__).parent
sys.path[:0]=[str(P/'contest/kickmix'),str(P/'contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
label=sys.argv[1]
known={
 'geo':('b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09',161250044,[645937431,645919208],762519716997.3185),
 'bridge':('817e7444ee34985cc4ff65a7813fa8b4b5c1353435be1a239d072a0ed9aede1d',161383324,[645937200,645919560],762519788417.6936)}
h,nops,totals,score=known[label];raw=P/f'{label}.kmb';assert sha(raw)==h
assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
spec=off.ProblemSpecDQI.benchmark_instance(num_shots=4096);p=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
tables=off.FieldTables(km.GF2Field(spec.degree));seeds=np.random.SeedSequence(39004537,pool_size=8).generate_state(16,dtype=np.uint64).reshape(-1,2,4)
c=km.Circuit.from_file(str(raw),format='kmb');q,m,a=off.validate_registers(c,spec);q=km.array(q);m=km.array(m)
assert c.num_qubits==900 and len(c)==nops and c.operation_statistics().num_toffoli_like==317207
r=[]
for i in range(2):
 rg,ss=[int.from_bytes(z,'little')for z in seeds[i]]
 s,b,y=off.sample_shots(spec,tables,np.random.default_rng(rg),2048,p)
 sim=km.Simulator(batch_size=2048,debug_print=False,counting_operations=True,seed=ss);sim.use_same_registers_as(c)
 qi=off.to_bits(s,12);bi=off.to_bits(b,12)
 sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t=time.perf_counter();sim.do(c)
 badq=(sim.read_across_shots(q)^qi).any(axis=0);bada=sim.read_across_shots(a).any(axis=0);badb=(sim.read_across_shots(m)^bi).any(axis=0);phase=sim.read_phase_flipped_across_shots()^y
 result={'shots':2048,'input_rng':rg,'sim_seed':ss,'value_errors':int((badq|bada).sum()),'raw_phase_errors':int(phase.sum()),'mask_errors':int(badb.sum()),'ancilla_errors':int(bada.sum()),'active_T_total':int(sim.operation_statistics().num_toffoli_like),'native_seconds':time.perf_counter()-t}
 assert all(result[k]==0 for k in ('value_errors','raw_phase_errors','mask_errors','ancilla_errors')) and result['active_T_total']==totals[i]
 r.append(result);print(label,result,flush=True)
out={'circuit_sha256':h,'native_sha256':sha(km.__file__),'verifier_sha256':sha(off.__file__),'width':c.num_qubits,'static_T':int(c.operation_statistics().num_toffoli_like),'instructions':len(c),'batches':r,'prior_verified_official_score':score,'scope':'unchanged frozen native decoder, actual official sampler and simulator, no new candidate'}
(P/f'{label}-receipt.json').write_text(json.dumps(out,indent=2))
