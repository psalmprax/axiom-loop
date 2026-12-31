"""Fixed input/output labels on the bidirectional line. Exhaustive GL(3,2) panel."""
import json
import random
from collections import defaultdict
import numpy as np
import qiskit
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Operator
from qiskit.transpiler import CouplingMap
from qiskit.synthesis import synth_cnot_depth_line_kms
import pytket
from pytket.passes import CliffordSimp
from logical import EDGES, SWAP_ROUTE, GOAL, action, shortest, require


def panel():
    rng = random.Random(48715)
    words = {GOAL: SWAP_ROUTE}
    for _ in range(50000):
        w = "".join(rng.choices("0123", k=rng.randrange(9, 21)))
        words.setdefault(action(w), w)
        if len(words) == 168:
            return words
    raise RuntimeError("incomplete panel")


def compile_one(rows, word):
    ref = QuantumCircuit(3)
    tk = pytket.Circuit(3)
    for symbol in word:
        pair = EDGES[int(symbol)]
        ref.cx(*pair)
        tk.CX(*pair)
    goal = Operator(ref)
    counts = {}
    local = QuantumCircuit(3)
    for symbol in shortest(rows)[0]:
        local.cx(*EDGES[int(symbol)])
    matrix = np.array([[(v >> j) & 1 for j in range(3)] for v in rows], dtype=bool)
    generic = transpile(ref, basis_gates=["cx", "u"], coupling_map=CouplingMap.from_line(3),
                        initial_layout=[0,1,2], optimization_level=3, seed_transpiler=19)
    require(generic.layout.final_index_layout() == [0,1,2], "layout permutation")
    for name,obj in [("NEXUS", local), ("Qiskit_L3", generic),
                     ("Qiskit_KMS", synth_cnot_depth_line_kms(matrix))]:
        require(goal.equiv(Operator(obj)), "unitary mismatch")
        for op in obj.data:
            if len(op.qubits) > 1:
                require(op.operation.name == "cx" and
                        tuple(obj.find_bit(q).index for q in op.qubits) in EDGES, "nonlocal")
        counts[name] = obj.count_ops().get("cx", 0)
    CliffordSimp(allow_swaps=False).apply(tk)
    require(all(a == b for a,b in tk.implicit_qubit_permutation().items()), "permuted output")
    require(Operator(ref.reverse_bits()).equiv(Operator(tk.get_unitary())), "TKET mismatch")
    local_only = all(len(g.qubits) <= 1 or (g.op.type == pytket.OpType.CX and
                     tuple(q.index[0] for q in g.qubits) in EDGES) for g in tk.get_commands())
    counts["TKET_CliffordSimp"] = tk.n_gates_of_type(pytket.OpType.CX) if local_only else None
    return counts


def benchmark():
    results = defaultdict(list)
    for rows, word in panel().items():
        counts = compile_one(rows, word)
        if rows == GOAL:
            remote = counts
        for key, value in counts.items():
            if value is not None:
                results[key].append((value, counts["NEXUS"]))
    return dict(qiskit=qiskit.__version__, pytket=pytket.__version__, remote=remote,
                maps=168, local_unitary_verified={
                    name: dict(valid=len(pairs), nonlocal_excluded=168-len(pairs),
                               cx=sum(a for a,b in pairs), matched_nexus_cx=sum(b for a,b in pairs),
                               nexus_wins=sum(a>b for a,b in pairs), ties=sum(a==b for a,b in pairs),
                               nexus_losses=sum(a<b for a,b in pairs))
                    for name,pairs in results.items()})


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
