"""Fresh independent general Clifford small-panel against actual Stim tableau."""
from pathlib import Path
import sys,json,random,math
import numpy as np
import stim
P=Path(__file__).resolve().parent
from oracle import dense_state,dense_expectation,clifford_expectation
from verify import dense_crosscheck
rr=random.Random(202612311555)
r=[]
for n in range(2,13):
 for trial in range(5):
  gates=[]
  for k in range(12*n+5):
   op=rr.choice(["H","S","SDG","X","Y","Z","CX","CZ","SWAP"])
   qs=rr.sample(range(n),2 if op in ("CX","CZ","SWAP")else 1)
   gates.append([op,*qs])
  c=stim.Circuit()
  for op,*q in gates:c.append("S_DAG"if op=="SDG"else op,q)
  sim=stim.TableauSimulator(seed=trial+11);sim.set_num_qubits(n);sim.do(c)
  v=sim.state_vector(endian="little").astype(complex)
  local=dense_state(n,gates)
  # Stim returns complex64, normalized in float32; precision tolerance from
  # actual type is explicitly different from exact mathematical oracle.
  inner=np.vdot(local,v);aligned=v*np.conj(inner/abs(inner))
  maxerr=float(np.max(np.abs(local-aligned)));normerr=abs(float(np.vdot(v,v).real)-1)
  assert maxerr<=2e-7 and normerr<=2e-7,(n,trial,maxerr,normerr)
  tests=[]
  for s in sim.canonical_stabilizers():
   f=[(q,"IXYZ"[s[q]])for q in range(n)if s[q]]
   tests.append((f,int(s.sign.real)))
  for k in range(12):
   f=[(q,a)for q in range(n)if(a:=rr.choice("IXYZ"))!="I"]
   a=stim.PauliString("".join(dict(f).get(q,"I")for q in range(n)))
   tests.append((f,int(sim.peek_observable_expectation(a))))
  mx=0.0
  for f,want in tests:
   a=dense_expectation(local,f,n);b=clifford_expectation(n,gates,f).ideal
   assert abs(a-want)<=2e-10 and b==want,(n,trial,f,want,a,b)
   mx=max(mx,abs(a-want))
  r.append(dict(width=n,trial=trial,gates=len(gates),statevector_amplitude_error=format(maxerr,".17g"),
                statevector_norm_error=format(normerr,".17g"),observables=len(tests),dense_vs_exact_expectation_error=format(mx,".17g"),all_exact_pauli_agree=True))
  print(n,trial,maxerr,len(tests),flush=True)
(P/'dense-stim-independent.json').write_text(json.dumps(dict(passed=True,stim_version=stim.__version__,scope="general Clifford 2..12 statevector and signed Pauli cross-check; numerical tolerance 2e-7 for Stim complex64, exact integer Pauli agreement",cases=r,case_count=len(r),observable_count=sum(x['observables']for x in r)),indent=2))
