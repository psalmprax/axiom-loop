import sys,hashlib,json,time,numpy as np
from pathlib import Path
D=Path(__file__).parent;R=D.parent
sys.path[:0]=[str(R/'assets/contest/kickmix'),str(R/'assets/contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
import full_mode_narrow as f
source=R/'assets/cost58.kmb';cand=D/'full_mode_narrow.kmb';build=json.loads((D/'full-mode-build.json').read_text());assert [f.sha(x)for x in (source,cand)]==[build['source_sha256'],build['candidate_sha256']]
N=128;spec=off.ProblemSpecDQI.benchmark_instance(num_shots=N)
rg=np.random.default_rng(202612311455);x=f.A;bv=np.zeros(4095,dtype=np.int64)
for c in f.B[::-1]:bv=f.mul(bv,x)^c
S=np.zeros((N,70),dtype=np.int64);M=np.zeros((N,4095),dtype=np.int64);phase=np.zeros(N,dtype=bool);labels=[]
for i in range(N):
 w=20+(i%16);supp=np.concatenate(([2730],rg.choice(np.delete(np.arange(4095),2730),w-1,replace=False)));e=rg.integers(1,4096,size=w,dtype=np.int64)
 S[i]=np.bitwise_xor.reduce(f.mul(e[None,:],x[(np.arange(1,71)[:,None]*supp[None,:])%4095]),axis=1)
 key=(1<<(6+i%6)) if i<96 else (0xfc0 ^ (i&63));raw=rg.integers(0,4096,size=len(f.idx),dtype=np.int64);raw[:32]=key
 M[i,f.idx]=f.D2[f.mul(bv[f.idx],f.ich[raw])];phase[i]=sum((int(a)&int(b)).bit_count() for a,b in zip(e,M[i,supp]))&1
 labels.append((w,key))
qi=off.to_bits(S,12);bi=off.to_bits(M,12);circuits=[km.Circuit.from_file(str(p),format='kmb')for p in (source,cand)];records=[]
for seed in (202612311457,202612311459):
 vals=[]
 for cc in circuits:
  q,m,a=map(km.array,off.validate_registers(cc,spec));sim=km.Simulator(batch_size=N,debug_print=False,counting_operations=True,seed=seed);sim.use_same_registers_as(cc);sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);t=time.perf_counter();sim.do(cc);elapsed=time.perf_counter()-t
  qo,mo,ao,ph=sim.read_across_shots(q),sim.read_across_shots(m),sim.read_across_shots(a),sim.read_phase_flipped_across_shots();v=(qo^qi).any(axis=0)|ao.any(axis=0);raw=ph^phase;mm=(mo^bi).any(axis=0);st=sim.operation_statistics();vals.append(dict(value_indices=np.flatnonzero(v).tolist(),phase_indices=np.flatnonzero(raw).tolist(),exclusive_phase_indices=np.flatnonzero(raw&~v).tolist(),mask_indices=np.flatnonzero(mm).tolist(),T=int(st.num_toffoli_like),seconds=elapsed,phase_digest=hashlib.sha256(np.packbits(ph).tobytes()).hexdigest()))
 records.append(dict(seed=seed,source=vals[0],candidate=vals[1],delta_T=vals[0]['T']-vals[1]['T']))
 print(records[-1],flush=True)
res={'scope':'constructed genuine legal weight20..35 syndromes, each includes pivot2730; raw masks constructed with fixed anchor zero and a unique full12 high-bit mode frequency>=32, six single-high-bit and combined high-bit modes; two original native simulator seeds; no official score claim','actual_distinct_inputs':N,'actual_native_lanes_each':N*2,'labels':labels,'records':records};(D/'targeted.json').write_text(json.dumps(res,indent=2));assert all(not x['candidate']['mask_indices'] and x['candidate']['value_indices']==x['source']['value_indices'] and x['candidate']['phase_indices']==x['source']['phase_indices'] for x in records)
