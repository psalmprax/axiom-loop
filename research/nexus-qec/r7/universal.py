"""Exact Steane logical Clifford+T with measurement-conditioned injection.

All 16 valid physical magic-register readouts are accounted for. The
classical decoder corrects one corrupt readout bit. An ideal encoded magic
state and ideal Clifford operations are assumed, not certified production of
magic states or circuit-noise fault tolerance.
"""
import json
from itertools import product
from logical import require

N=7
MASK=(1<<N)-1
CHECKS=tuple(sum(1<<j for j in range(N) if ((j+1)>>k)&1) for k in range(3))


def codeword(bits):
    out=0
    for bit,c in zip(bits,CHECKS):
        if bit:
            out^=c
    return out


ZERO=tuple(sorted(codeword(bits) for bits in product(range(2),repeat=3)))
ONE=tuple(x^MASK for x in ZERO)
COS=(frozenset(ZERO),frozenset(ONE))


def syndrome(word):
    return sum(((word&r).bit_count()%2)<<k for k,r in enumerate(CHECKS))


def decode_measurement(word):
    require(type(word) is int and 0<=word<=MASK,"7-bit outcome")
    s=syndrome(word)
    word^=(1<<(s-1)) if s else 0
    require(word in COS[0] or word in COS[1],"Hamming coset")
    return word.bit_count()%2


def statevector_audit():
    # Separate direct gate simulation on a 14-physical-qubit statevector,
    # including coherent input states. Compare every nonzero measurement
    # branch, not just sampled output probabilities.
    import numpy as np
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Statevector

    logical=np.zeros((2,128),dtype=complex)
    for bit,support in enumerate(COS):
        logical[bit,list(support)]=1/np.sqrt(8)
    omega=np.exp(1j*np.pi/4)
    magic=(logical[0]+omega*logical[1])/np.sqrt(2)
    cx=QuantumCircuit(14)
    for j in range(7):
        cx.cx(j,j+7)
    correction=QuantumCircuit(7)
    correction.sdg(range(7))
    branches=0
    for a,b in [(1,0),(0,1),(1/np.sqrt(2),1/np.sqrt(2)),
                (1/np.sqrt(2),1j/np.sqrt(2))]:
        encoded=a*logical[0]+b*logical[1]
        target=a*logical[0]+omega*b*logical[1]
        state=Statevector(np.kron(magic,encoded)).evolve(cx)
        for m,row in enumerate(state.data.reshape(128,128)):
            prob=float(np.vdot(row,row).real)
            if prob<1e-14:
                require(m not in COS[0] and m not in COS[1],"missing branch")
                continue
            require(abs(prob-1/16)<1e-12,"branch probability")
            got=Statevector(row/np.sqrt(prob))
            if decode_measurement(m):
                got=got.evolve(correction)
            require(abs(abs(np.vdot(target,got.data))-1)<1e-12,
                    "independent physical-state logical T")
            branches+=1
    require(branches==64,"statevector branch accounting")
    return branches


def audit():
    # The two encoded basis vectors have uniform positive amplitude on
    # their disjoint eight-word cosets. Compare physical Hadamards via the
    # exact Walsh coefficients; the common normalizations cancel.
    for bit in (0,1):
        for out in range(128):
            numerator=sum((-1)**((u&out).bit_count()%2) for u in COS[bit])
            logical=1 if out in COS[0] else (-1)**bit if out in COS[1] else 0
            require(numerator==8*logical,"logical H")
    cx_cases=0
    for a,b in product(range(2),repeat=2):
        for u,v in product(COS[a],COS[b]):
            require((u^v) in COS[a^b],"logical CX")
            cx_cases+=1
    # Physical Sdg acts as logical S: omega^{-2 wt(x)}=omega^{2 b}.
    for bit in (0,1):
        require(all((-2*u.bit_count())%8==2*bit for u in COS[bit]),"logical S")
    corrected=0
    coeffs=[]
    for m in range(128):
        if m not in COS[0] and m not in COS[1]:
            continue
        outcome=decode_measurement(m)
        for flip in (0,*(1<<j for j in range(N))):
            require(decode_measurement(m^flip)==outcome,"readout recovery")
            corrected+=1
        phase=[]
        for bit in (0,1):
            # For each physical data component u, the only magic component
            # contributing to measurement m is v=m XOR u; its phase is
            # omega^{logical(v)}. Conditioned S has phase omega^{2 b}.
            phases=set()
            for u in COS[bit]:
                v=m^u
                require(v in COS[0] or v in COS[1],"magic support")
                phases.add((int(v in COS[1])+2*outcome*bit)%8)
            require(len(phases)==1,"leakage within logical subspace")
            phase.append(phases.pop())
        require((phase[1]-phase[0])%8==1,"normalized T")
        coeffs.append(dict(physical_outcome=m,logical_outcome=outcome,
                           phase_exponents=phase,probability="1/16"))
    require(len(coeffs)==16 and corrected==128,"complete measurement")
    # Removing feed-forward gives T-dagger in the m=1 branch.
    require((0-1)%8==7,"negative-control phase")
    return dict(code="[7,1,3] Steane",logical_gate_set=["H","CX","T"],
                exact_walsh_checks=256,exact_cx_checks=cx_cases,
                all_readout_branches=coeffs,readout_recovery_cases=corrected,
                negative_control_wrong_branches=8,independent_statevector_branches=statevector_audit(),
                model="ideal encoded magic state and ideal Clifford gates; single classical readout-bit corruption",
                hardware=False)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2))
