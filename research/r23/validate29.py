import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import thermal_relaxation_error, depolarizing_error, pauli_error
from replay29 import profiles, cases, losses
from timed import schedule


def oracle(source,probe,choice,p,c,t,zz):
    n = len(p)
    ((layout,gates),late) = choice
    def state(a,b,z):
        psi = np.zeros(1<<n,complex)
        for word,amp in [(a,1),(b,np.exp(1j*z))]:
            physical = sum(((word>>i)&1)<<layout[i] for i in range(n))
            psi[physical] = amp/np.sqrt(2)
        return psi
    def run(w):
        for a,b in source:
            w ^= ((w>>a)&1)<<b
        return w
    q = QuantumCircuit(n)
    psi = state(*probe)
    q.set_density_matrix(np.outer(psi,psi.conj()))
    for op,a,b in schedule(n,gates,c,late)[0]:
        if op=='idle':
            q.append(thermal_relaxation_error(p[a][0]*1000,t[a]*1000,b).to_instruction(),[a])
        else:
            q.cx(a,b)
            q.append(depolarizing_error(4*c[a,b][0]/3,2).to_instruction(),[a,b])
            q.append(pauli_error([('ZZ',zz),('II',1-zz)]).to_instruction(),[a,b])
    q.save_density_matrix()
    sim = AerSimulator(method='density_matrix',max_parallel_threads=1)
    rho = np.asarray(sim.run(q,shots=1).result().data(0)['density_matrix'])
    a,b,z = probe
    target = state(run(a),run(b),z)
    return 1-np.vdot(target,rho@target).real


if __name__=='__main__':
    args = ([(1.,0.,0.)]*2,[1.,1.],{(0,1):(0.,10.)},((0,1),((0,1),)),False)
    # ZZ leaves the two even-parity branches invariant, but destroys odd/even coherence.
    np.testing.assert_allclose(losses(*args,[(0,1,1.),(0,2,1.)],.5),[0,.5],atol=1e-12)
    np.testing.assert_allclose(losses(*args,[(0,1,0.)],0,.25),[.25])
    for i,(name,p,c,t) in enumerate(profiles()):
        source,test,choices = next(cases(i,p,c,t,1))
        for choice in choices:
            item,late = choice
            for z,probe in zip((0.,.002,.01),test):
                delta = abs(oracle(source,probe,choice,p,c,t,z)-losses(p,t,c,item,late,[probe],z)[0])
                print(name,z,delta,flush=True)
                if not delta<1e-10:
                    raise ArithmeticError('Aer mismatch')
