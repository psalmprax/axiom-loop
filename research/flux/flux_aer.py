"""Full density-matrix test of the two FLUX witnesses, without R29 simulation."""
from math import pi
import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import pauli_error
from flux import parse

circuits = ('3 | 1>0 0>1 1>2 0>1 2>1','3 | 1>2 0>1 1>2 0>1 1>0 2>1')
sim = AerSimulator(method='density_matrix',max_parallel_threads=1)
for p in (.002,.01,.05):
    r = 1-2*p
    threshold = (r**4-r**5)/(1+r**4)
    for code in circuits:
        sig = parse(code)
        jobs,probes = [],[]
        for x in range(8):
            for y in range(x+1,8):
                phase = np.exp(1j*pi*(x+2*y)/13)
                q = QuantumCircuit(3)
                psi = np.zeros(8,complex)
                psi[x],psi[y] = 1/np.sqrt(2),phase/np.sqrt(2)
                q.set_density_matrix(np.outer(psi,psi.conj()))
                for term in code.split('|')[1].split():
                    a,b = map(int,term.split('>'))
                    q.cx(a,b)
                    q.append(pauli_error([('ZZ',p),('II',1-p)]).to_instruction(),[a,b])
                q.save_density_matrix()
                jobs.append(q)
                def target(z):
                    a,b,c = z&1,(z>>1)&1,z>>2
                    return (a^b)+2*(a^b^c)+4*(a^c)
                ideal = np.zeros(8,complex)
                ideal[target(x)],ideal[target(y)] = psi[x],psi[y]
                probes.append((x^y,ideal))
        result = sim.run(jobs,shots=1).result()
        fidelities = []
        for i,(d,ideal) in enumerate(probes):
            rho = np.asarray(result.data(i)['density_matrix'])
            f = np.vdot(ideal,rho@ideal).real
            assert abs(f-(1+r**sig.exposure(d))/2)<1e-12
            fidelities.append(f)
        print(p,len(sig.marks),min(fidelities),np.mean(fidelities),threshold)
