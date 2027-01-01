import sys,hashlib,json,time,numpy as np
from pathlib import Path
D=Path(__file__).parent;R=D.parent
sys.path[:0]=[str(R/'assets/contest/kickmix'),str(R/'assets/contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
import full_mode_narrow as f
source=R/'assets/cost58.kmb';cand=D/'full_mode_combined.kmb';build=json.loads((D/'combined-build.json').read_text());assert f.sha(cand)==build['candidate_sha256'] and f.sha(source)=='66927a3a273f74a9ae43ee24be2f00cc3547c25e9c6b34644fe401d78c192f7b'
circuits=[km.Circuit.from_file(str(p),format='kmb')for p in (source,cand)];records=[]
for tag,path in [('frozen570',R/'assets/narrow-delivery/chart/frozen.npz'),('independent426',R/'assets/narrow-delivery/peer/independent-stress-panel.npz')]:
 data=np.load(path);S,M,phase=[data[k]for k in ('syndrome','mask','phase')];N=len(phase);spec=off.ProblemSpecDQI.benchmark_instance(num_shots=N);qi=off.to_bits(S,12);bi=off.to_bits(M,12)
 for seed in (202612311427,202612311429):
  vals=[]
  for cc in circuits:
   q,m,a=map(km.array,off.validate_registers(cc,spec));sim=km.Simulator(batch_size=N,debug_print=False,counting_operations=True,seed=seed);sim.use_same_registers_as(cc);sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t=time.perf_counter();sim.do(cc);elapsed=time.perf_counter()-t
   qo,mo,ao,ph=sim.read_across_shots(q),sim.read_across_shots(m),sim.read_across_shots(a),sim.read_phase_flipped_across_shots();v=(qo^qi).any(axis=0)|ao.any(axis=0);raw=ph^phase;mm=(mo^bi).any(axis=0);st=sim.operation_statistics();vals.append(dict(value_indices=np.flatnonzero(v).tolist(),phase_indices=np.flatnonzero(raw).tolist(),exclusive_phase_indices=np.flatnonzero(raw&~v).tolist(),mask_indices=np.flatnonzero(mm).tolist(),T=int(st.num_toffoli_like),seconds=elapsed,phase_digest=hashlib.sha256(np.packbits(ph).tobytes()).hexdigest()))
  row=dict(panel=tag,panel_sha256=f.sha(path),N=N,seed=seed,source=vals[0],candidate=vals[1],delta_T=vals[0]['T']-vals[1]['T']);records.append(row);print(tag,seed,'value',[len(v['value_indices'])for v in vals],'exclusive_phase',[len(v['exclusive_phase_indices'])for v in vals],'mask',[len(v['mask_indices'])for v in vals],'delta T',row['delta_T'],flush=True)
res={'scope':'paired frozen570 and independent426 weighted stress panels; same two original simulator seeds; no official score claim','actual_lanes_each':1992,'records':records,'passed':all(not x['candidate']['mask_indices'] and x['candidate']['value_indices']==x['source']['value_indices'] and x['candidate']['exclusive_phase_indices']==x['source']['exclusive_phase_indices'] for x in records)};(D/'combined-stress.json').write_text(json.dumps(res,indent=2));assert res['passed']
