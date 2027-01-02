"""R3 code 6, purifying reference and physical decoding on the three-wire line."""
from fractions import Fraction as F
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import partial_trace, DensityMatrix
from qiskit_aer import AerSimulator
from qiskit_aer.noise import pauli_error
from code_order import probabilities, overlap
from flux import parse

short = '3 | 0>1 1>2 0>1 2>1'
long = '3 | 1>2 2>1 1>2 0>1 1>2'
decode = '3 | 1>0 2>1'
jobs,refs = [],[]
for program in (short,long):
    sig = parse(program)
    assert sig.rows==(1,5,7)
    combined = sig.then(parse(decode))
    assert combined.rows==(4,2,7)
    assert sum(m&1 for m in sig.marks)==int(program==short)
    assert sum(m&1 for m in combined.marks)==2+int(program==short)
    for p in (F(1,100),F(1,5)):
        for j in range(9):
            t = F(j,8)
            psi = np.zeros(16,complex)
            for x in range(8):
                a,b,c = x&1,x>>1&1,x>>2
                ref = a^b^c
                psi[x+8*ref] = np.sqrt(float(t if ref==0 else 1-t)*(3 if b==c else 1)/8)
            logical = np.array([np.sqrt(float(t)),0,0,np.sqrt(float(1-t))])
            for noisy in (False,True):
                qc = QuantumCircuit(4)
                qc.set_density_matrix(np.outer(psi,psi.conj()))
                for block,noise in ((program,True),(decode,noisy)):
                    for term in block.split('|')[1].split():
                        a,b = map(int,term.split('>'))
                        qc.cx(a,b)
                        if noise:
                            qc.append(pauli_error([('ZZ',float(p)),('II',float(1-p))]).to_instruction(),[a,b])
                qc.save_density_matrix()
                jobs.append(qc)
                k = int(program==short)+2*noisy
                odd = (1-(1-2*p)**k)/2
                expected = 1-4*t*(1-t)*odd
                refs.append((logical,float(expected)))
                if j==4 and p==F(1,100):
                    print(program,noisy,float(overlap(sig,probabilities(6),p)),float(expected))
from fused import search
for (_,k),path in search().items():
    for p in (F(1,100),F(1,5)):
        for j in range(9):
            t = F(j,8)
            psi = np.zeros(16,complex)
            for x,w in enumerate(probabilities(6,t)):
                psi[x+8*(x.bit_count()%2)] = np.sqrt(float(w))
            qc = QuantumCircuit(4)
            qc.set_density_matrix(np.outer(psi,psi.conj()))
            for a,b in path:
                qc.cx(a,b)
                qc.append(pauli_error([('ZZ',float(p)),('II',float(1-p))]).to_instruction(),[a,b])
            qc.save_density_matrix()
            jobs.append(qc)
            logical = np.array([np.sqrt(float(t)),0,0,np.sqrt(float(1-t))])
            refs.append((logical,float(1-4*t*(1-t)*2*p*(1-p))))
res = AerSimulator(method='density_matrix',max_parallel_threads=1).run(jobs,shots=1).result()
diffs = []
for i,(state,expected) in enumerate(refs):
    rho = partial_trace(DensityMatrix(res.data(i)['density_matrix']),[0,1]).data
    diffs.append(abs(np.vdot(state,rho@state)-expected))
assert len(diffs)==108 and max(diffs)<1e-12
print(len(diffs),max(diffs))
