import sys,json,hashlib
from pathlib import Path
import numpy as np
P=Path(sys.argv[1]); mode=sys.argv[2]
sys.path[:0]=[str(P/'contest/kickmix'),str(P/'contest/verifiers')]
import kickmix as km
from dqi import verify_submission_dqi as off
sha=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
assert sha(off.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
if mode=='full':
 p=P/'cost58.kmb';assert sha(p)=='90576c7f55b5f2a596c3e5ad83e3414489e1e62407e627195f29603d05c97cac'
 c=km.Circuit.from_file(str(p),format='kmb'); n=512
 spec=off.ProblemSpecDQI.benchmark_instance(num_shots=n); weights=off.optimal_dqi_weights(spec.m,spec.max_errors,spec.degree,spec.r)**2
 q,m,a=off.validate_registers(c,spec);q=km.array(q);m=km.array(m)
 s,b,y=off.sample_shots(spec,off.FieldTables(km.GF2Field(spec.degree)),np.random.default_rng(2026123112345),n,weights)
 sim=km.Simulator(batch_size=n,debug_print=False,counting_operations=True,seed=2026123112346);sim.use_same_registers_as(c)
 qi=off.to_bits(s,12);bi=off.to_bits(b,12);sim.write_across_shots(q,qi);sim.write_across_shots(m,bi);sim.do(c)
 r=dict(shots=n,seed=2026123112345,sim_seed=2026123112346,width=c.num_qubits,instructions=len(c),static_T=int(c.operation_statistics().num_toffoli_like),active_T_total=int(sim.operation_statistics().num_toffoli_like),syndrome_errors=int((sim.read_across_shots(q)^qi).any(axis=0).sum()),mask_errors=int((sim.read_across_shots(m)^bi).any(axis=0).sum()),ancilla_errors=int(sim.read_across_shots(a).any(axis=0).sum()),phase_errors=int((sim.read_phase_flipped_across_shots()^y).sum()))
else:
 def mul(a,b):
  c=0
  while b:
   if b&1:c^=a
   b>>=1;a<<=1
   if a&64:a^=0x43
  return c
 def inv(x):return next((i for i in range(1,64) if mul(x,i)==1),0)
 def trace(x):
  r=0
  for _ in range(6):r^=x;x=mul(x,x)
  assert r in (0,1);return r
 def bits(v):return ((v[None,:]>>np.arange(6,dtype=np.uint64)[:,None])&1).astype(bool)
 p=P/'cost58/fourier10-trace6.kmb';assert sha(p)=='ff82dfc64c609ceac32459f2c631e15e54971b3ff4c2d2e165405113bdee7a6d'
 c=km.Circuit.from_file(str(p),format='kmb');x=np.repeat(np.arange(64,dtype=np.uint64),64);y=np.tile(np.arange(64,dtype=np.uint64),64);ph=np.array([trace(mul(inv(int(a)),int(b))) for a,b in zip(x,y)],bool)
 sim=km.Simulator(batch_size=4096,seed=2026123112347);sim.use_same_registers_as(c)
 for name,v in [('den',x),('num',y)]:sim.write_across_shots(c.register_data[name],bits(v))
 sim.do(c)
 r=dict(shots=4096,seed=2026123112347,width=c.num_qubits,static_T=int(c.operation_statistics().num_toffoli_like),input_errors=sum(int((sim.read_across_shots(c.register_data[name])^bits(v)).any(axis=0).sum()) for name,v in [('den',x),('num',y)]),ancilla_errors=int(sim.read_across_shots(km.array([km.q(i) for i in range(12,c.num_qubits)])).any(axis=0).sum()),phase_errors=int((sim.read_phase_flipped_across_shots()^ph).sum()))
print(json.dumps(r))
