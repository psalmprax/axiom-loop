"""Reference-entangled input for each nonzero three-wire binary subspace."""
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import pauli_error
from fractions import Fraction
from itertools import combinations_with_replacement
import numpy as np
from domain import A,B,parse,fidelity,span

sim = AerSimulator(method='density_matrix',max_parallel_threads=1)
spaces = {tuple(span(3,g)) for g in combinations_with_replacement(range(1,8),3)}
assert len(spaces)==15
jobs,refs=[],[]
for code in (A,B):
    for space in sorted(spaces):
        psi = np.zeros(64,complex)
        target = np.zeros(64,complex)
        for x in space:
            a,b,c = x&1,(x>>1)&1,x>>2
            y = (a^b)+2*(a^b^c)+4*(a^c)
            psi[x+8*x]=target[y+8*x]=1/np.sqrt(len(space))
        for p in (Fraction(1,100),Fraction(1,5)):
            q = QuantumCircuit(6)
            q.set_density_matrix(np.outer(psi,psi.conj()))
            for term in code.split('|')[1].split():
                a,b = map(int,term.split('>'))
                q.cx(a,b)
                q.append(pauli_error([('ZZ',float(p)),('II',float(1-p))]).to_instruction(),[a,b])
            q.save_density_matrix()
            jobs.append(q)
            refs.append((target,float(fidelity(parse(code),space,p))))
result = sim.run(jobs,shots=1).result()
diffs = [abs(np.vdot(t,np.asarray(result.data(i)['density_matrix'])@t)-f)
         for i,(t,f) in enumerate(refs)]
assert len(diffs)==60 and max(diffs)<1e-12
print('reference checks, max deviation',len(diffs),max(diffs))
