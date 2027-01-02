"""Prepare purifications explicitly. Compare ideal logical map to noisy gate orders."""
from fractions import Fraction as F
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import partial_trace, Statevector
from qiskit_aer import AerSimulator
from qiskit_aer.noise import pauli_error
from code_order import P,Q,parse,overlap,probabilities

jobs,refs=[],[]
for m in (3,6):
    for j in range(9):
        psi = np.zeros(16,complex)
        target = np.zeros_like(psi)
        for x in range(8):
            a,b,c = x&1,x>>1&1,x>>2
            ref = a^b^c
            y = a+2*ref+4*c
            heavy = (a==b) if m==3 else (b==c)
            weight = ((8-j) if ref else j)/8
            amp = np.sqrt(weight*(3 if heavy else 1)/8)
            psi[x+8*ref] = target[y+8*ref] = amp
        if j==4:
            for i in range(3):
                reduced = partial_trace(Statevector(psi),[k for k in range(4) if k!=i])
                np.testing.assert_allclose(reduced.data,np.eye(2)/2,atol=1e-14)
        for code,order in ((P,(0,2)),(Q,(2,0))):
            for p in (F(1,100),F(1,5)):
                qc = QuantumCircuit(4)
                qc.set_density_matrix(np.outer(psi,psi.conj()))
                for ctrl in order:
                    qc.cx(ctrl,1)
                    qc.append(pauli_error([('ZZ',float(p)),('II',float(1-p))]).to_instruction(),[ctrl,1])
                qc.save_density_matrix()
                jobs.append(qc)
                refs.append((target,float(overlap(parse(code),probabilities(m,F(j,8)),p))))
result = AerSimulator(method='density_matrix',max_parallel_threads=1).run(jobs,shots=1).result()
diffs = [abs(np.vdot(t,np.asarray(result.data(i)['density_matrix'])@t)-f)
         for i,(t,f) in enumerate(refs)]
assert len(diffs)==72 and max(diffs)<1e-12
print(len(diffs),max(diffs))
