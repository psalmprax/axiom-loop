"""Portable mid-circuit experiment. No account access or job submission."""
import json
import numpy as np
import qiskit
from qiskit import QuantumCircuit
from logical import circuit, require
from flows import verify_live


def portable(src):
    verify_live(src)
    active = sorted(src.get_final_qubit_coordinates())
    label = {q:i for i,q in enumerate(active)}
    qc = QuantumCircuit(len(active), src.num_measurements)
    k = 0
    for op in src:
        name = op.name
        if name in ("DETECTOR", "OBSERVABLE_INCLUDE", "QUBIT_COORDS"):
            continue
        if name == "TICK":
            qc.barrier()
            continue
        ids = [label[t.value] for t in op.targets_copy()]
        if name == "CX":
            for u,v in zip(ids[::2], ids[1::2], strict=True):
                qc.cx(u,v)
        elif name == "H":
            qc.h(ids)
        elif name in ("M","MX","MR","MRX","R","RX"):
            if name.startswith("M"):
                if name.endswith("X"):
                    qc.h(ids)
                for q in ids:
                    qc.measure(q,k)
                    k += 1
            if "R" in name:
                qc.reset(ids)
                if name.endswith("X"):
                    qc.h(ids)
        else:
            raise ValueError(name)
    require(k == src.num_measurements, "classical mapping")
    return qc


def audit_counts(src, counts, shots):
    """Raw detector/observable check. No decoding or trust in provider provenance."""
    require(type(shots) is int and shots > 0 and sum(counts.values()) == shots, "shot count")
    rows = []
    for bits, n in counts.items():
        require(len(bits)==src.num_measurements and not set(bits)-set("01")
                and type(n) is int and n>0, "malformed counts")
        rows.append([x=="1" for x in reversed(bits)])
    det, obs = src.compile_m2d_converter().convert(measurements=np.array(rows, dtype=bool),
                                                  separate_observables=True)
    return dict(shots=shots, raw_detector_events=sum(n for n,v in zip(counts.values(),det)
                                                     if v.any()),
                raw_logical_errors=sum(n for n,v in zip(counts.values(),obs) if v.any()))


def crosscheck():
    import qiskit_aer as aer
    sim = aer.AerSimulator(method="stabilizer", max_parallel_threads=1)
    results = {}
    for word,native in [("0102010",False), ("2020",True)]:
        for b in "xz":
            src = circuit(word,b,native)
            qc = portable(src)
            job = sim.run(qc, seed_simulator=123, shots=512)
            summary = audit_counts(src, job.result().get_counts(), 512)
            require(not summary["raw_logical_errors"] and not summary["raw_detector_events"],
                    "ideal cross-simulator mismatch")
            results[word+b] = dict(summary, qubits=qc.num_qubits, depth=qc.depth(),
                                    gates=dict(qc.count_ops()), signed_flows=6)
    return dict(qiskit=qiskit.__version__, aer=aer.__version__, simulator=True, results=results)


if __name__ == "__main__":
    print(json.dumps(crosscheck(), indent=2))
