from pathlib import Path
import sys,time,json,hashlib
import numpy as np
P=Path(__file__).resolve().parent
A=P.parent/'r3/assets'
sys.path[:0]=[str(A/'contest/kickmix'),str(A/'contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
tag=sys.argv[1];final=len(sys.argv)>2 and sys.argv[2]=='final';label=tag+('-final' if final else '');b=json.loads((P/f'{label}-build.json').read_text());paths=[A/f'{tag}.kmb' if tag!='combined' else P.parent/'r3/narrow-architecture/full_mode_combined.kmb',P/(f'{tag}-final.kmb' if final else f'{tag}-classical.kmb')]
assert [sha(p)for p in paths]==[b['source_sha256'],b['candidate_sha256']]
cs=[km.Circuit.from_file(str(p),format='kmb')for p in paths]
assert all(c.num_qubits==889 for c in cs)
assert [len(c)for c in cs]==[b['old_instructions'],b['candidate_instructions']]
assert all(c.operation_statistics().num_toffoli_like==b['static_T_like']for c in cs)
spec=off.ProblemSpecDQI.benchmark_instance(num_shots=4096);p=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
tabs=off.FieldTables(km.GF2Field(spec.degree));regs=[off.validate_registers(c,spec)for c in cs]
Q=km.array([km.q(i)for i in range(cs[0].num_qubits)]);B=km.array([km.b(i)for i in range(cs[0].num_bits)])
def dig(a):return hashlib.sha256(np.packbits(np.asarray(a).reshape(-1)).tobytes()).hexdigest()
def run(c,reg,qi,bi,y,seed,dirty=None):
 N=qi.shape[1]if dirty is None else dirty[0].shape[1]
 s=km.Simulator(batch_size=N,debug_print=False,counting_operations=True,seed=seed);s.use_same_registers_as(c)
 q,m,a=reg;q=km.array(q);m=km.array(m)
 if dirty is None:s.write_across_shots(q,qi);s.write_across_shots(m,bi)
 else:s.write_across_shots(Q,dirty[0]);s.write_across_shots(B,dirty[1])
 t=time.monotonic();s.do(c);elapsed=time.monotonic()-t
 qs=s.read_across_shots(Q);bs=s.read_across_shots(B);ph=s.read_phase_flipped_across_shots()
 stat=s.operation_statistics()
 v=dict(all_q_digest=dig(qs),all_b_digest=dig(bs),phase_digest=dig(ph),active_T_total=int(stat.num_toffoli_like),active_instructions=int(stat.num_instructions),elapsed_ms=round(elapsed*1000))
 if dirty is None:
  bad=(s.read_across_shots(q)^qi).any(axis=0)|s.read_across_shots(a).any(axis=0)
  pe=ph^y
  v.update(value_errors=int(bad.sum()),exclusive_phase_errors=int((pe&~bad).sum()),raw_phase_errors=int(pe.sum()),mask_errors=int((s.read_across_shots(m)^bi).any(axis=0).sum()))
 return v
rows=[]
for seedseq in [301230114500,20261231131507]:
 seeds=np.random.SeedSequence(seedseq,pool_size=8).generate_state(8,dtype=np.uint64).reshape(-1,2,4)
 rg,rs=[int.from_bytes(z,'little')for z in seeds[0]]
 s,bits,y=off.sample_shots(spec,tabs,np.random.default_rng(rg),2048,p);qi=off.to_bits(s,12);bi=off.to_bits(bits,12)
 vs=[run(c,r,qi,bi,y,rs)for c,r in zip(cs,regs)]
 assert all(vs[0][k]==vs[1][k]for k in vs[0] if k not in ('active_instructions','elapsed_ms')),vs
 assert vs[1]['active_instructions']<vs[0]['active_instructions']
 rows.append(dict(kind='official',seed=seedseq,shots=2048,source=vs[0],candidate=vs[1]));print(tag,rows[-1],flush=True)
for seed in [144060,239101]:
 rng=np.random.default_rng(seed);N=256
 dirty=[rng.integers(0,2,size=(n,N),dtype=np.int8).astype(bool)for n in [cs[0].num_qubits,cs[0].num_bits]]
 vs=[run(c,r,None,None,None,seed+3,dirty=dirty)for c,r in zip(cs,regs)]
 assert all(vs[0][k]==vs[1][k]for k in vs[0] if k not in ('active_instructions','elapsed_ms')),vs
 assert vs[1]['active_instructions']<vs[0]['active_instructions']
 rows.append(dict(kind='fully_dirty',seed=seed,shots=N,source=vs[0],candidate=vs[1]));print(tag,rows[-1],flush=True)
(P/f'{label}-native.json').write_text(json.dumps(dict(scope='paired complete native source and candidate, all classical and quantum bits plus phase digests; official sampler and fully dirty register controls',tag=tag,source_sha256=sha(paths[0]),candidate_sha256=sha(paths[1]),static_T=cs[0].operation_statistics().num_toffoli_like,rows=rows),indent=2))
