"""Offline compilation only. Never submits work to a provider."""
import hashlib
import io
import json
from collections import Counter
from qiskit import qpy, transpile
from qiskit.providers.fake_provider import GenericBackendV2
from qiskit.transpiler import CouplingMap
from qiskit_aer import AerSimulator
from execution import portable, audit_counts
from logical import circuit, require


def placement(qc):
    """Descend weighted line distance by best deterministic pair exchange."""
    graph = Counter(tuple(sorted(qc.find_bit(q).index for q in op.qubits))
                    for op in qc.data if op.operation.name == "cx")
    neighbors = [Counter() for _ in qc.qubits]
    for (i,j),weight in graph.items():
        neighbors[i][j] = neighbors[j][i] = weight
    positions = list(range(qc.num_qubits))

    def delta(i,j):
        return sum(weight * (abs(positions[j]-positions[k])-abs(positions[i]-positions[k]))
                   for k,weight in neighbors[i].items() if k != j)

    while True:
        gain,i,j = min((delta(i,j)+delta(j,i),i,j)
                       for i in range(len(positions)) for j in range(i))
        if gain >= 0:
            return positions
        positions[i],positions[j] = positions[j],positions[i]


def prepare(src, backend, optimize=False, seed=19):
    qc = portable(src)
    if backend.num_qubits < qc.num_qubits:
        raise ValueError("device too small")
    routed = transpile(qc, backend=backend, seed_transpiler=seed, optimization_level=1,
                       initial_layout=placement(qc) if optimize else list(range(qc.num_qubits)))
    for op in routed.data:
        if op.operation.name == "barrier":
            continue
        indices = tuple(routed.find_bit(q).index for q in op.qubits)
        require(backend.target.instruction_supported(operation_name=op.operation.name,
                                                      qargs=indices), "unsupported instruction")
    require(routed.num_clbits == qc.num_clbits and
            routed.count_ops().get("measure") == qc.num_clbits, "incomplete measurement")
    return routed


def check_line():
    device = GenericBackendV2(51, basis_gates=["id","rz","sx","x","cx"],
                              coupling_map=CouplingMap.from_line(51),seed=19)
    sim = AerSimulator(method="stabilizer", max_parallel_threads=1)
    results = {}
    for word,native in [("0102010",False), ("2020",True)]:
        for b in "xz":
            src = circuit(word,b,native)
            for seed in (19, 719):
                for optimize in (False, True):
                    key = f"{word}-{b}-{seed}-" + ("placed" if optimize else "identity")
                    qc = prepare(src, device, optimize, seed)
                    buf = io.BytesIO()
                    qpy.dump(qc, buf)
                    buf.seek(0)
                    restored, = qpy.load(buf)
                    counts = sim.run(restored, shots=128, seed_simulator=378).result().get_counts()
                    summary = audit_counts(src, counts, 128)
                    require(not summary["raw_logical_errors"] and not summary["raw_detector_events"],
                            "routed circuit disagrees")
                    results[key] = dict(summary, depth=qc.depth(), cx=qc.count_ops()["cx"],
                                            qpy_sha256=hashlib.sha256(buf.getvalue()).hexdigest())
    return dict(synthetic_line=True, hardware=False, results=results)


if __name__ == "__main__":
    print(json.dumps(check_line(), indent=2))
