"""Simulate the circuit directly. Compare joint branch masses with the filter."""
import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import pauli_error
from frame import chain,decode,distribution,risk,SEED

def run(m,ps,es,known):
    size = 1<<m
    state = np.zeros(size*4,complex)
    for j in (0,1):
        for b in range(size):
            if not known and b:
                continue
            odd = b.bit_count()%2
            amp = np.sqrt((1.5-odd)/size) if known else 1.
            state[(j^odd)+2*b+2*size*j] = (1j**j)*amp/np.sqrt(2)
    qc = QuantumCircuit(m+2)
    qc.set_density_matrix(np.outer(state,state.conj()))
    for i,p in enumerate(ps):
        qc.cx(i,i+1)
        qc.append(pauli_error([('ZZ',p),('II',1-p)]).to_instruction(),[i,i+1])
    for i in range(m):
        qc.h(i)
    qc.save_density_matrix()
    rho = np.asarray(AerSimulator(method='density_matrix',max_parallel_threads=1).run(qc,shots=1).result().data(0)['density_matrix'])
    ideal = np.array([1.,0.,0.,1j])/np.sqrt(2)
    branches = [rho[x::size,x::size] for x in range(size)]
    measured = [float(np.trace(b).real) for b in branches]
    prior = distribution(ps) if known else [1/size]*size
    np.testing.assert_allclose(measured,prior,atol=1e-12,rtol=0)
    error = 0.
    for y in range(size):
        bits = [(y>>i)&1 for i in range(m)]
        branch = np.zeros((4,4),complex)
        for x,b in enumerate(branches):
            weight = np.prod([e if (x^y)>>i&1 else 1-e for i,e in enumerate(es)])
            branch += weight*b
        frame = decode(bits,ps,es,parity_family=known)
        z = np.diag([1,(-1)**frame]*2)
        loss = float(np.trace(branch).real-np.vdot(ideal,z@branch@z@ideal).real)
        if known:
            expected = chain(bits,ps,es)[1]*np.trace(branch).real
            assert abs(loss-expected)<1e-12
        error += loss
    predicted = risk(prior,es,lambda bits:decode(bits,ps,es,parity_family=known))
    assert abs(error-predicted)<1e-12
    return abs(error-predicted)

if __name__=='__main__':
    deltas = []
    for m in range(2,7):
        for known in (True,False):
            for ps,es in [([.01]*m,[.01]*m),([.003*(i+1) for i in range(m)],[.006*(m-i) for i in range(m)])]:
                deltas.append(run(m,ps,es,known))
    print(len(deltas),'Aer runs, maximum error',max(deltas))
