"""Noiseless controlled interferometry with explicit gate-phase conventions."""
import numpy as np
from itertools import product
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from genesis import infer,lift_laws,refine

I = np.eye(2,dtype=complex)
X = I[::-1]
Y = np.array([[0,-1j],[1j,0]])
Z = np.diag([1.,-1.])
gates = [I,X,Y,Z]


def fingerprint(u):
    # Pauli-transfer entries of the uncontrolled single-qubit channel.
    return tuple(round((np.trace(v@u@w@u.conj().T)/2).real)
                 for v,w in product(gates[1:],repeat=2))


def channel(a,b):
    return symbols.index(fingerprint(gates[b]@gates[a]))


def observe_phase(a,b):
    ref = gates[base[4*a+b]]
    outcomes = []
    for axis in ('X','Y'):
        qc = QuantumCircuit(2)
        qc.h(0)
        # Compare branch 0 = canonical representative, branch 1 = product.
        qc.unitary(np.kron(ref,np.diag([1,0]))+np.kron(gates[b]@gates[a],np.diag([0,1])),[0,1])
        if axis=='Y':
            qc.sdg(0)
        qc.h(0)
        probs = Statevector.from_instruction(qc).probabilities([0])
        outcomes.append(round(probs[0]-probs[1]))
    return [(1,0),(0,1),(-1,0),(0,-1)].index(tuple(outcomes))


def compose(x,y):
    i,j = x%4,y%4
    return base[4*i+j]+4*((x//4+y//4+phase[4*i+j])%4)


def physical(x):
    return 1j**(x//4)*gates[x%4]


if __name__=='__main__':
    symbols = [fingerprint(u) for u in gates]
    base,log = infer(channel)
    assert len(log)==5
    assert all(base[4*a+b]==channel(a,b) for a,b in product(range(4),repeat=2))
    assert base[4*1+3]==base[4*3+1]
    phase,probes = infer(observe_phase,models=lift_laws(base))
    print('channel queries',log,'phase queries',probes)
    assert len(probes)==4
    assert all(phase[4*a+b]==observe_phase(a,b) for a,b in product(range(4),repeat=2))
    assert compose(1,3)!=compose(3,1)
    for a,b in product(range(16),repeat=2):
        np.testing.assert_array_equal(physical(compose(a,b)),physical(b)@physical(a))
    assert all(compose(compose(a,b),c)==compose(a,compose(b,c))
               for a,b,c in product(range(16),repeat=3))
    # Branch 0 always executes X then Z. Branch 1 either matches or reverses.
    for target in (0,1):
        for reversed_order in (False,True):
            qc = QuantumCircuit(2)
            if target:
                qc.x(1)
            qc.h(0)
            qc.x(0)
            qc.cx(0,1)
            qc.cz(0,1)
            qc.x(0)
            for op in (qc.cz,qc.cx) if reversed_order else (qc.cx,qc.cz):
                op(0,1)
            qc.h(0)
            prob = Statevector.from_instruction(qc).probabilities([0])
            np.testing.assert_allclose(prob,[0,1] if reversed_order else [1,0],atol=1e-12)
            print('input',target,'reverse',reversed_order,prob)
    print('256 products and 4096 triples verified')

    # Context probes. Standalone conjugation, then real/imaginary amplitudes
    # against an idle arm of a controlled operation on |0>, |+>, or |+i>.
    rays = np.array([[1,0],[1,1],[1,1j]],complex)
    rays[1:] /= np.sqrt(2)
    def read(x,probe):
        u = physical(x)
        if probe < 9:
            return fingerprint(u)[probe]
        v = rays[(probe-9)//2]
        amp = np.vdot(v,u@v)
        return round(amp.real if probe%2 else amp.imag)

    for count,expected in [(9,4),(15,16)]:
        chosen,classes = refine(range(16),range(count),read)
        assert len(classes)==expected
        print('probe library',count,'chosen',chosen,'classes',len(classes))

    from genesis import close_words
    def execute(word):
        u = I
        for a in word:
            u = gates[a]@u
        return u

    for controlled in (False,True):
        def observe(word):
            u = execute(word)
            observation = fingerprint(u)
            if controlled:
                amplitudes = [np.vdot(v,u@v) for v in rays]
                observation += tuple((round(z.real),round(z.imag)) for z in amplitudes)
            return observation

        reps,edges = close_words((),(1,2,3),lambda w,a:w+(a,),observe)
        print('controlled',controlled,'inferred size',len(reps),'edges',len(edges))
        names = {observe(w):i for i,w in enumerate(reps)}
        for length in range(7):
            for word in product((1,2,3),repeat=length):
                state = 0
                for token in word:
                    state = edges[state,token]
                assert names[observe(word)]==state
        assert len(reps)==(16 if controlled else 4)
        if controlled:
            recovered = [next(x for x in range(16) if np.array_equal(execute(w),physical(x))) for w in reps]
            assert len(set(recovered))==16
            for i,j in product(range(16),repeat=2):
                k = names[observe(reps[i]+reps[j])]
                assert recovered[k]==compose(recovered[i],recovered[j])
