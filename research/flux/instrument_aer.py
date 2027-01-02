"""Cross-check logical output by projecting the measured wires from Aer."""
from itertools import product
import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import pauli_error

jobs,refs=[],[]
for t in (0.,.125,.5,.875,1.):
    for phase in (0.,.83):
        logical = np.array([np.sqrt(t),0,0,np.sqrt(1-t)*np.exp(1j*phase)])
        for aux in (np.sqrt(np.array([3,1,1,3])/8),
                    np.array([1,2j,-3,4j])/np.sqrt(30)):
            psi = np.zeros(16,complex)
            for j,b,c in product(range(2),repeat=3):
                psi[(j^b^c)+2*b+4*c+8*j] = aux[b+2*c]*logical[3*j]
            for p in (0.,.01,.2, .5):
                qc = QuantumCircuit(4)
                qc.set_density_matrix(np.outer(psi,psi.conj()))
                for a,b in ((0,1),(1,2)):
                    qc.cx(a,b)
                    qc.append(pauli_error([('ZZ',p),('II',1-p)]).to_instruction(),[a,b])
                qc.h(0)
                qc.h(1)
                qc.save_density_matrix()
                jobs.append(qc)
                refs.append((t,logical))
result = AerSimulator(method='density_matrix',max_parallel_threads=1).run(jobs,shots=1).result()
deltas = []
for k,(t,logical) in enumerate(refs):
    rho = np.asarray(result.data(k)['density_matrix'])
    for e in (0.,.005,.01,.02):
        out = np.zeros((4,4),complex)
        for actual in range(4):
            branch = rho[actual::4,actual::4]
            for flips in range(4):
                w = flips.bit_count()
                reported = actual^flips
                z = np.diag([1,(-1)**reported.bit_count()]*2)
                out += e**w*(1-e)**(2-w)*(z@branch@z)
        assert abs(np.trace(out)-1)<1e-12
        predicted = 1-4*t*(1-t)*2*e*(1-e)
        deltas.append(abs(np.vdot(logical,out@logical)-predicted))
assert len(deltas)==320 and max(deltas)<1e-12
print(len(jobs),'Aer evolutions',len(deltas),'comparisons',max(deltas))
