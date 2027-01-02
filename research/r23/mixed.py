"""Pre-routing optimization of contiguous standard CX blocks."""
from native import compile_native


def optimize(circuit):
    from qiskit.circuit.library import CXGate
    out = circuit.copy_empty_like()
    block = []

    def flush():
        if not block:
            return
        wires = sorted({q for pair in block for q in pair})
        if len(wires) > 64 or len(block) == 1:
            for a, b in block:
                out.cx(a, b)
        else:
            local = {q:i for i,q in enumerate(wires)}
            for a, b in compile_native(len(wires), [(local[a],local[b]) for a,b in block]):
                out.cx(wires[a], wires[b])
        block.clear()

    for item in circuit.data:
        op = item.operation
        if op.base_class is CXGate and op.ctrl_state == 1 and op.label is None:
            block.append(tuple(circuit.find_bit(q).index for q in item.qubits))
        else:
            flush()
            out.append(op, item.qubits, item.clbits)
    flush()
    return out


if __name__ == '__main__':
    from random import Random
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import CXGate
    from qiskit.quantum_info import Operator
    import numpy as np
    before = after = 0
    for seed in range(48):
        rng = Random(26000+seed)
        qc = QuantumCircuit(6, global_phase=0.125)
        for k in range(4):
            qc.h(k)
            qc.rz(rng.random(), 5)
            for _ in range(24):
                qc.cx(*rng.sample(range(6), 2))
            qc.append(CXGate(ctrl_state=0), [2,3])
            qc.ccx(0,1,2)
        result = optimize(qc)
        np.testing.assert_allclose(Operator(qc).data, Operator(result).data, atol=1e-12, rtol=0)
        before += qc.count_ops()['cx']
        after += result.count_ops()['cx']
    print('48 mixed circuits, standard CX counts', before, after)
    qc = QuantumCircuit(2,1)
    qc.cx(0,1)
    qc.measure(1,0)
    qc.cx(0,1)
    assert optimize(qc) == qc
