"""Fresh independent non-Clifford exact-MPS vs dense amplitudes."""
from pathlib import Path
import sys,json,random,math
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'tensor'))
from exact_mps import ExactMPS,ResourceRefusal
from oracle import dense_state
rng=random.Random(202612311812)
rows=[]
for n in range(2,13):
 for trial in range(3):
  gates=[]
  # Force superposition and T-phase, then mixed nonlocal Clifford/CCX/CCZ.
  for q in range(n):
   gates.append(['H',q])
   if (q+trial)%3!=0:gates.append([rng.choice(['T','TDG','S','SDG']),q])
  for j in range(3):
   name=rng.choice(['CX','CZ','CCX','CCZ'])if n>=3 else rng.choice(['CX','CZ'])
   gates.append([name,*rng.sample(range(n),3 if name.startswith('CC') else 2)])
   gates.append([rng.choice(['H','X','Y','Z','T','TDG']),rng.randrange(n)])
  # Small-state budget deliberately avoids pretending generic MPS scalability.
  s=ExactMPS(n,max_bond=64,max_bytes=128*1024**2)
  for op,*q in gates:s.apply(op,*q)
  assert s.norm_is_one()
  state=dense_state(n,gates)
  ids=list(range(1<<n)) if n<=8 else sorted(set([0,(1<<n)-1,*rng.sample(range(1<<n),128)]))
  mx=0.0
  for i in ids:
   z,e=s.amplitude([(i>>q)&1 for q in range(n)])
   a=complex(z[0]+z[1]*math.sqrt(2),z[2]+z[3]*math.sqrt(2))*2**(-e)
   er=abs(a-state[i]);assert er<2e-10,(n,trial,i,a,state[i],er)
   mx=max(mx,er)
  rows.append(dict(width=n,trial=trial,gates=len(gates),amplitudes=len(ids),full_vector_test=n<=8,
                   exact_norm=True,max_dense_amplitude_error=format(mx,".17g"),max_bond=s.metrics()['max_bond']))
  print(n,trial,len(ids),mx,flush=True)
# Failure must be atomic, not a truncated state.
s=ExactMPS(4,max_bond=1,max_bytes=10_000_000);s.apply('H',0);before=s.fingerprint()
try:s.apply('CCX',0,1,3)
except ResourceRefusal:pass
else:raise AssertionError("exceeded bond accepted")
assert s.fingerprint()==before
(P/'tensor-independent.json').write_text(json.dumps(dict(passed=True,scope="fresh exact MPS 2..12 qubits, full amplitudes at 2..8 and 128+ deterministic sampled amplitude indices at 9..12; non-Clifford mixed circuits, exact norm and cap refusal",cases=rows,amplitude_checks=sum(x['amplitudes']for x in rows),atomic_cap_refusal=True),indent=2))
