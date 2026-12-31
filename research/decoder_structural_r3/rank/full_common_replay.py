from pathlib import Path
import hashlib,sys,json,time,gc
import numpy as np
P=Path(__file__).parent
sys.path[:0]=[str(P.parent/'assets/contest/kickmix'),str(P.parent/'assets/contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off

def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dg(x):return hashlib.sha256(np.packbits(x,axis=None).tobytes()).hexdigest()
assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
label=sys.argv[1];n=int(sys.argv[2]);variant=sys.argv[3]if len(sys.argv)>3 else '';suffix=('-'+variant)if variant else '';r=json.loads((P/f'{label}-common-rank{suffix}-receipt.json').read_text());spec=off.ProblemSpecDQI.benchmark_instance(num_shots=n);p=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2;tables=off.FieldTables(km.GF2Field(spec.degree));rg=202612311505119;ss=202612311505121
s,b,y=off.sample_shots(spec,tables,np.random.default_rng(rg),n,p);qi=off.to_bits(s,12);bi=off.to_bits(b,12);res=[];refs=[]
for name,raw,h in [('source',P.parent/'assets'/f'{label}.kmb',r['source_sha256']),('candidate',P/f'{label}-common-rank{suffix}.kmb',r['candidate_sha256'])]:
 assert sha(raw)==h;c=km.Circuit.from_file(str(raw),format='kmb');q,m,a=off.validate_registers(c,spec);q=km.array(q);m=km.array(m);sim=km.Simulator(batch_size=n,debug_print=False,counting_operations=True,seed=ss);sim.use_same_registers_as(c);sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t=time.monotonic();sim.do(c);qv=sim.read_across_shots(q);mv=sim.read_across_shots(m);av=sim.read_across_shots(a);pv=sim.read_phase_flipped_across_shots();badq=(qv^qi).any(axis=0);bada=av.any(axis=0);badb=(mv^bi).any(axis=0);phase=pv^y;entry=dict(label=name,sha256=h,width=c.num_qubits,instructions=len(c),static_T=int(c.operation_statistics().num_toffoli_like),active_T_total=int(sim.operation_statistics().num_toffoli_like),value_errors=int((badq|bada).sum()),raw_phase_errors=int(phase.sum()),exclusive_phase_errors=int((phase&~(badq|bada|badb)).sum()),mask_errors=int(badb.sum()),ancilla_errors=int(bada.sum()),value_digest=dg(qv),mask_digest=dg(mv),ancilla_digest=dg(av),phase_digest=dg(pv),error_indices=np.where(badq|bada|badb|phase)[0].tolist(),seconds=round(time.monotonic()-t,3));res.append(entry);print(entry,flush=True)
 del c,sim,q,m,a,qv,mv,av,pv;gc.collect()
 assert res[-1]['width']==889
assert all(res[0][k]==res[1][k]for k in ('value_errors','raw_phase_errors','exclusive_phase_errors','mask_errors','ancilla_errors','value_digest','mask_digest','ancilla_digest','phase_digest','error_indices'))
assert res[0]['static_T']-res[1]['static_T']==24 and res[0]['active_T_total']>=res[1]['active_T_total']
out=dict(passed=True,official_core_only=True,actual_matched_shots=n,input_seed=rg,sim_seed=ss,input_digest=dg(qi),mask_input_digest=dg(bi),expected_phase_digest=dg(y),native_sha256=sha(km.__file__),official_verifier_sha256=sha(off.__file__),active_T_reduction=res[0]['active_T_total']-res[1]['active_T_total'],results=res)
(P/f'{label}-full-common{suffix}-receipt-{n}.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');print(out,flush=True)
