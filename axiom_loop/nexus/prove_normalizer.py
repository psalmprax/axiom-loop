"""Independent native field unit/zero normalization basis audit."""
from pathlib import Path
import sys,hashlib,json
import numpy as np
A=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
pins={'contest/contest/kickmix/kickmix.so':'c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e','components/trillion2-native/endpoint-normalize63-forward.kmb':'82887870d667b4de683533a663b86adfbaf4ec16c1e1dbd5960c5e25720c6d1a'}
for path,h in pins.items():
 with (A/path).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
sys.path.insert(0,str(A/'contest/contest/kickmix'));import kickmix as km
c=km.Circuit.from_file(str(A/'components/trillion2-native/endpoint-normalize63-forward.kmb'),format='kmb')
def gf(a,b):
 z=0
 while b:
  if b&1:z^=a
  b>>=1;a<<=1
  if a&4096:a^=0x1053
 return z
def powgf(a,n):
 y=1
 while n:
  if n&1:y=gf(y,a)
  a=gf(a,a);n>>=1
 return y
inv=np.array([powgf(a,4094) if a else 1 for a in range(4096)])
basis=[0]+[1<<i for i in range(12)]
rows=[]
for lo in range(0,4096,128):
 vals=np.repeat(np.arange(lo,lo+128),len(basis))
 word=np.tile(np.array(basis),128);N=len(vals)
 rng=np.random.default_rng(202612311811+lo)
 state=rng.integers(0,2,(864,N),dtype=np.uint8).astype(bool)
 def put(start,x):state[start:start+12]=((x[None,:]>>np.arange(12)[:,None])&1).astype(bool)
 put(792,vals);put(816,vals);put(768,word);put(780,word);put(804,word);put(828,word)
 q=km.array([km.q(i) for i in range(864)]);qa=km.array([km.q(i) for i in range(c.num_qubits)])
 z=km.Simulator(batch_size=N,seed=202612311812+lo);z.use_same_registers_as(c);z.write_across_shots(q,state);z.do(c);a=z.read_across_shots(qa)
 exp=state.copy()
 expected=np.array([gf(int(v),int(inv[u]))for u,v in zip(vals,word)])
 expected_square=np.array([gf(int(v),int(v))for v in expected])
 for start,w in ((768,expected),(780,expected),(804,expected_square),(828,expected_square)):
  exp[start:start+12]=((w[None,:]>>np.arange(12)[:,None])&1).astype(bool)
 ve=int((a[:864]^exp).any(axis=0).sum());ae=int(a[864:].any(axis=0).sum());pe=int(z.read_phase_flipped_across_shots().sum())
 assert not(ve or ae or pe),(lo,ve,ae,pe)
 rows.append({'lo':lo,'lanes':N,'value_errors':ve,'ancilla_errors':ae,'phase_errors':pe})
 print(rows[-1],flush=True)
r={'passed':True,'scope':'exhaustive all 4096 scalar values x 13 simultaneous numerator basis vectors, both pinned endpoint normalizers; independent polynomial field oracle','lanes':sum(x['lanes']for x in rows),'scalar_values':4096,'basis_per_scalar':13,'native_width':c.num_qubits,'rows':rows,'pins':pins}
out.write_text(json.dumps(r,indent=2)+'\n')
