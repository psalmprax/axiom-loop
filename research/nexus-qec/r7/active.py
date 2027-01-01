"""Steane encoded CX with measurement-conditioned Pauli corrections in flight.

Each scenario injects at most one specified data Pauli before one of two
recovery cycles. Preparation, syndrome gates, resets and corrections are
ideal in this experiment; the R7 surface-code arm separately tests noisy
native gates without claiming this Steane recovery is circuit-fault tolerant.
"""
import json
import hashlib
from itertools import product
import stim
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit_aer import AerSimulator

CHECKS = [[j for j in range(7) if (j+1)>>k&1] for k in range(3)]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def encoder(basis):
    rows = []
    for b in "XZ":
        for support in CHECKS:
            rows.append(stim.PauliString("".join(b if j in support else "_" for j in range(7))))
    rows.append(stim.PauliString(basis.upper()*7))
    return stim.Tableau.from_stabilizers(rows).to_circuit()


def initialize(qc,qubits,basis,bit):
    for op in encoder(basis):
        t = [qubits[x.value] for x in op.targets_copy()]
        if op.name in ("H","S","X","Z"):
            getattr(qc,op.name.lower())(t)
        elif op.name == "CX":
            for a,b in zip(t[::2],t[1::2]):
                qc.cx(a,b)
        else:
            raise ValueError(op.name)
    if bit:
        getattr(qc,"z" if basis=="x" else "x")(qubits)


def recover(qc,data,anc,syndrome,feedback):
    for kind,reg in zip("zx",syndrome):
        for k,support in enumerate(CHECKS):
            qc.reset(anc)
            if kind=="x":
                qc.h(anc)
                for j in support:
                    qc.cx(anc,data[j])
                qc.h(anc)
            else:
                for j in support:
                    qc.cx(data[j],anc)
            qc.measure(anc,reg[k])
    if feedback:
        for reg,op in zip(syndrome,("x","z")):
            for j in range(7):
                with qc.if_test((reg,j+1)):
                    getattr(qc,op)(data[j])


def experiment(basis,bits,fault=None,feedback=True):
    a=QuantumRegister(7,"a")
    b=QuantumRegister(7,"b")
    anc=QuantumRegister(2,"anc")
    regs=[ClassicalRegister(3,f"s{epoch}{block}{kind}") for epoch,block,kind
          in product(range(2),range(2),"zx")]
    output=ClassicalRegister(14,"out")
    qc=QuantumCircuit(a,b,anc,*regs,output)
    blocks=[a,b]
    for j in range(2):
        initialize(qc,blocks[j],basis,bits>>j&1)
    for epoch in range(2):
        if fault is not None and fault[0]==epoch:
            _,block,j,pauli=fault
            getattr(qc,pauli.lower())(blocks[block][j])
        for block in range(2):
            k=4*epoch+2*block
            recover(qc,blocks[block],anc[block],regs[k:k+2],feedback)
        if epoch==0:
            qc.cx(a,b)
    if basis=="x":
        qc.h(a)
        qc.h(b)
    qc.measure([*a,*b],output)
    expected=bits ^ (((bits&1)<<1) if basis=="z" else ((bits&2)>>1))
    return qc,expected


def errors(counts,expected,fault,feedback=True):
    wrong=bad_syndrome=0
    for bitstring,n in counts.items():
        fields=bitstring.split()
        require(len(fields)==9,"classical register mapping")
        out=fields[0][::-1]
        lane=sum((sum(map(int,out[j*7:(j+1)*7]))%2)<<j for j in range(2))
        wrong+=n*(lane!=expected)
        syndrome=[int(x,2) for x in reversed(fields[1:])]
        if feedback:
            want=[0]*8
            if fault:
                epoch,block,qubit,pauli=fault
                k=4*epoch+2*block
                want[k]=(qubit+1) if pauli in "XY" else 0
                want[k+1]=(qubit+1) if pauli in "ZY" else 0
            bad_syndrome+=n*(syndrome!=want)
    return wrong,bad_syndrome


def run():
    sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    cases=[None,*product(range(2),range(2),range(7),"XYZ")]
    rows=[]
    for basis in "xz":
        for bits in range(4):
            circuits=[]
            expected=[]
            for fault in cases:
                qc,truth=experiment(basis,bits,fault)
                circuits.append(qc)
                expected.append(truth)
            shots=8
            result=sim.run(circuits,shots=shots,seed_simulator=785+bits).result()
            fail=synd=0
            h=hashlib.sha256()
            for i,fault in enumerate(cases):
                counts=result.get_counts(i)
                wrong,bad=errors(counts,expected[i],fault)
                fail+=wrong
                synd+=bad
                h.update(json.dumps(counts,sort_keys=True).encode())
            require(fail==synd==0,"feedback experiment failed")
            rows.append(dict(basis=basis,input=bits,cases=len(cases),shots=len(cases)*shots,
                             logical_errors=fail,syndrome_errors=synd,sample_sha256=h.hexdigest()))
    fault=(1,1,0,"X")
    qc,truth=experiment("z",0,fault,False)
    negative=errors(sim.run(qc,shots=32,seed_simulator=86).result().get_counts(),truth,fault,False)[0]
    require(negative==32,"disabled-feedback negative control")
    return dict(model="ideal extraction and conditional correction; at most one injected data Pauli",
                rows=rows,total_cases=sum(r["cases"] for r in rows),total_shots=sum(r["shots"] for r in rows),
                errors=sum(r["logical_errors"] for r in rows),syndrome_errors=sum(r["syndrome_errors"] for r in rows),
                disabled_feedback_negative_errors=negative,hardware=False)


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
