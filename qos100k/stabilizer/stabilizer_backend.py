"""CPU Clifford-only virtual backend, exact noiseless stabilizer sampling.

Stim 1.16.0. Large certified reference charts avoid dense tableau allocation;
large general terminal Clifford circuits with ≤64 readouts use exact backward Pauli descent; arbitrary circuits otherwise use the standard Stim reference when admitted.
No T, CCX, arbitrary-angle, or arbitrary statevector simulation is claimed.
"""
from __future__ import annotations

import hashlib
import json
import math
import platform
from typing import Callable

import numpy as np
import stim

PINNED_STIM = "1.16.0"
if stim.__version__ != PINNED_STIM:
    raise RuntimeError(f"requires Stim {PINNED_STIM}, got {stim.__version__}")

VERSION = "qos.circuit.v1"
NAME = "stabilizer-stim-v1"
BATCH = 256
MAX_QUBITS = 100_000
MAX_SHOTS = 1_000_000
MAX_GATES = 2_000_000
MAX_MEMORY = 1_000_000_000
UNARY = frozenset(("H", "X", "Y", "Z", "S", "SDG", "M"))
BINARY = frozenset(("CX", "CZ", "SWAP"))
STIM_GATES = {"SDG": "S_DAG"}


def _integer(value, description, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{description} must be an integer in [{low},{high}]")
    return value


def validate(circuit: dict) -> None:
    if type(circuit) is not dict or set(circuit) != {"version", "qubits", "gates", "measure"}:
        raise ValueError("invalid qos.circuit.v1 fields")
    if circuit["version"] != VERSION:
        raise ValueError("unsupported circuit IR")
    n = _integer(circuit["qubits"], "qubits", 1, MAX_QUBITS)
    gates = circuit["gates"]
    if not isinstance(gates, (list, tuple)) or len(gates) > MAX_GATES:
        raise ValueError("gate sequence exceeds admitted budget")
    for g in gates:
        if not isinstance(g, (tuple, list)) or not g or type(g[0]) is not str:
            raise ValueError("invalid gate")
        op = g[0]
        if op in UNARY:
            if len(g) != 2:
                raise ValueError(f"invalid {op} arity")
        elif op in BINARY:
            if len(g) != 3:
                raise ValueError(f"invalid {op} arity")
        else:
            raise ValueError(f"unsupported non-Clifford or unknown operation: {op}")
        q = [_integer(i, "qubit index", 0, n-1) for i in g[1:]]
        if len(set(q)) != len(q):
            raise ValueError("gate operands must be distinct")
    measure = circuit["measure"]
    if not isinstance(measure, (list, tuple)) or len(measure) > n:
        raise ValueError("invalid terminal measure list")
    for q in measure:
        _integer(q, "measurement qubit", 0, n-1)
    if len(set(measure)) != len(measure):
        raise ValueError("terminal measurements must be unique")
    if not measure and not any(g[0] == "M" for g in gates):
        raise ValueError("at least one measurement required")


def _ghz_x_reference(circuit: dict) -> bool:
    """Certify a coherent tree-GHZ preparation followed by H on every wire.

    A connected CX tree maps the uniform root superposition to
    (|0...0>+|1...1>)/sqrt(2). After H^n, all-zero Z outcome has
    positive amplitude, so it is an admissible noiseless reference.
    """
    n = circuit["qubits"]
    g = circuit["gates"]
    if len(g) != 2*n or not g or g[0][0] != "H":
        return False
    seen = {g[0][1]}
    for op in g[1:n]:
        if op[0] != "CX" or op[1] not in seen or op[2] in seen:
            return False
        seen.add(op[2])
    if len(seen) != n:
        return False
    hz = g[n:]
    return all(x[0] == "H" for x in hz) and {x[1] for x in hz} == set(range(n))


def _reference_chart(circuit: dict):
    """Return exact valid packed reference, or None for general tableau path.

    Initial Hadamards on |0> are a tensor product and have |0...0> in
    support. Every remaining allowed monomial Clifford gate permutes basis
    states with phases only. Follow the zero branch through that permutation;
    any M is then a valid compatible measurement outcome. Later H is refused
    unless the explicit GHZ parity chart applies.
    """
    n = circuit["qubits"]
    bits = bytearray(n)
    out = bytearray()
    passed_h_layer = False
    for g in circuit["gates"]:
        op, q = g[0], g[1:]
        if op == "H":
            if passed_h_layer:
                if _ghz_x_reference(circuit):
                    count = len(circuit["measure"])
                    return ("certified-ghz-x", np.zeros((count+7)//8, dtype=np.uint8))
                return None
            continue
        passed_h_layer = True
        if op in ("X", "Y"):
            bits[q[0]] ^= 1
        elif op == "CX":
            bits[q[1]] ^= bits[q[0]]
        elif op == "SWAP":
            bits[q[0]], bits[q[1]] = bits[q[1]], bits[q[0]]
        elif op == "M":
            out.append(bits[q[0]])
        # Z/S/SDG/CZ only alter phase, not this support witness.
    out.extend(bits[q] for q in circuit["measure"])
    return ("certified-monomial", np.packbits(np.frombuffer(out, dtype=np.uint8), bitorder="little"))


def _pauli_eligible(circuit):
    """General large unitary Clifford with a bounded terminal readout."""
    return (circuit["qubits"] >= 2048 and 0 < len(circuit["measure"]) <= 64
            and not any(g[0] == "M" for g in circuit["gates"]))


def _pauli_reference(circuit):
    """Exact reference via backward commuting Pauli/F2 descent.

    For m terminal Z measurements, conjugate Z_j back through U. A product
    of these Paulis has deterministic expectation precisely when its
    initial X support is zero. Such a product is ± a diagonal Z string,
    with expectation ±1 on |0^n>. Every other parity expectation vanishes.
    Therefore the measured distribution is uniform on the affine binary
    subspace given by the kernel constraints. Any solution is a valid
    reference outcome; no dense n×n tableau is needed.
    """
    n = circuit["qubits"]
    unitary = _compile({**circuit, "measure": []})
    paul = []
    basis = {}
    kernel = []
    for j,q in enumerate(circuit["measure"]):
        p = stim.PauliString(n)
        p[q] = "Z"
        p = p.before(unitary)
        paul.append(p)
        xs,_ = p.to_numpy(bit_packed=True)
        a = int.from_bytes(xs.tobytes(),"little")
        v = 1 << j
        while a:
            k = a.bit_length()-1
            if k not in basis:
                basis[k] = (a,v)
                break
            b,u = basis[k]
            a ^= b
            v ^= u
        if not a:
            kernel.append(v)
    rows = {}
    for relation in kernel:
        p = stim.PauliString(n)
        for j,q in enumerate(paul):
            if relation >> j & 1:
                p *= q
        xs,_ = p.to_numpy(bit_packed=True)
        assert not xs.any() and p.sign in (1,-1)
        rhs = int(p.sign == -1)
        a = relation
        while a:
            k = a.bit_length()-1
            if k not in rows:
                rows[k] = (a,rhs)
                break
            b,r = rows[k]
            a ^= b
            rhs ^= r
        if not a and rhs:
            raise ArithmeticError("inconsistent stabilizer measurement constraints")
    solution = 0
    for k,(a,rhs) in sorted(rows.items()):
        if (a & solution).bit_count()%2 != rhs:
            solution |= 1<<k
    assert all((a&solution).bit_count()%2 == rhs for a,rhs in rows.values())
    m = len(paul)
    packed = np.frombuffer(solution.to_bytes((m+7)//8,"little"),dtype=np.uint8).copy()
    return "certified-terminal-pauli", packed


def estimate(circuit: dict, shots: int) -> dict:
    validate(circuit)
    shots = _integer(shots, "shots", 1, MAX_SHOTS)
    n = circuit["qubits"]
    m = sum(g[0] == "M" for g in circuit["gates"]) + len(circuit["measure"])
    chart = _reference_chart(circuit)
    # Conservative admission envelope, not a measured RSS prediction.
    # General reference tableau O(n²); extra factors account for workspace.
    pauli_chart = chart is None and _pauli_eligible(circuit)
    reference_bytes = 0 if chart is not None else (4*n*len(circuit["measure"]) if pauli_chart else 2*n*n)
    streaming = (min(shots, BATCH)*((m+7)//8)*4 +
                 min(shots, BATCH)*((n+7)//8)*8)
    memory = 64_000_000 + reference_bytes + streaming + 128*len(circuit["gates"]) + 16*m
    work = (len(circuit["gates"])+m)*((shots+63)//64)
    if pauli_chart:
        work += len(circuit["gates"])*len(circuit["measure"])
    elif chart is None:
        work += n*n//64
    return {"memory_bytes": int(memory), "work_units": int(work)}


def _compile(circuit: dict):
    n = circuit["qubits"]
    c = stim.Circuit()
    # Group consecutive same gates in bounded chunks: gate order preserved.
    pending = None
    targets = []
    def flush():
        nonlocal pending, targets
        if pending is not None:
            c.append(STIM_GATES.get(pending, pending), targets)
            pending, targets = None, []
    for g in circuit["gates"]:
        op = g[0]
        if pending != op or len(targets) + len(g)-1 > 4096:
            flush()
            pending = op
        targets.extend(g[1:])
    flush()
    if circuit["measure"]:
        for i in range(0, len(circuit["measure"]), 4096):
            c.append("M", list(circuit["measure"][i:i+4096]))
    # Include declared but untouched high wire as identity, ensuring actual
    # simulator dimension matches declared width without changing outcomes.
    if c.num_qubits < n:
        c.append("I", [n-1])
    assert c.num_qubits == n
    return c


def _execute(circuit: dict, shots: int, seed: int,
             observer: Callable[[np.ndarray], None] | None = None) -> dict:
    budget = estimate(circuit, shots)
    seed = _integer(seed, "seed", 0, 2**64-1)
    if budget["memory_bytes"] > MAX_MEMORY:
        raise ValueError("admission refused: generic dense reference exceeds 1GB envelope; use a certified supported structure")
    c = _compile(circuit)
    chart = _reference_chart(circuit)
    if chart is None and _pauli_eligible(circuit):
        chart = _pauli_reference(circuit)
    if chart is None:
        mode = "stim-general-tableau-reference"
        sampler = c.compile_sampler(seed=seed)
    else:
        mode, reference = chart
        assert reference.shape == ((c.num_measurements+7)//8,)
        sampler = c.compile_sampler(seed=seed, reference_sample=reference)
    measurement_wires = [g[1] for g in circuit["gates"] if g[0] == "M"] + list(circuit["measure"])
    m = len(measurement_wires)
    assert c.num_measurements == m
    preview_indices = sorted(set(range(min(4, m))) | set(range(max(0, m-4), m)))
    preview = []
    ones_table = np.array([x.bit_count() for x in range(256)], dtype=np.uint8)
    digest = hashlib.sha256()
    total_ones = 0
    for start in range(0, shots, BATCH):
        count = min(BATCH, shots-start)
        packed = sampler.sample(shots=count, bit_packed=True)
        assert packed.shape == (count, (m+7)//8) and packed.dtype == np.uint8
        if m % 8:
            if np.any(packed[:,-1] >> (m%8)):
                raise ArithmeticError("nonzero measurement padding")
        digest.update(packed.tobytes(order="C"))
        total_ones += int(ones_table[packed].sum(dtype=np.uint64))
        if start < 8:
            for row in packed[:min(count,8-start)]:
                preview.append([int((row[i//8] >> (i%8)) & 1) for i in preview_indices])
        if observer is not None:
            observer(packed)
    circuit_digest = hashlib.sha256(json.dumps(circuit, sort_keys=True, separators=(",",":")).encode()).hexdigest()
    return {
        "backend": NAME,
        "stim_version": stim.__version__,
        "numpy_version": np.__version__,
        "machine": platform.machine(),
        "mode": mode,
        "scope": "exact ideal Clifford stabilizer sampling only; no physical noise or arbitrary non-Clifford simulation",
        "qubits": int(c.num_qubits),
        "gate_count": len(circuit["gates"]) + len(circuit["measure"]),
        "toffoli_count": 0,
        "shots": shots,
        "measurement_count_per_shot": m,
        "measurement_bits": m,
        "measurement_sha256": digest.hexdigest(),
        "digest_format": "sha256 of concatenated shot-major little-endian bitpacked measurement rows, zero padded per row",
        "measurement_encoding": "sha256 of concatenated shot-major little-endian bitpacked measurement rows, zero padded per row",
        "circuit_sha256": circuit_digest,
        "chunk_shots": BATCH,
        "seed": seed,
        "total_measured_ones": total_ones,
        "preview": {"measurement_indices": preview_indices, "qubit_indices": [measurement_wires[i] for i in preview_indices], "first_shots": preview},
        "estimate": budget,
    }


def execute(n: int, gates: list[tuple], shots: int, seed: int) -> dict:
    """Simple API: explicit M gates required; no implicit measurement."""
    return _execute({"version": VERSION, "qubits": n, "gates": gates, "measure": []}, shots, seed)


class Backend:
    name = NAME
    dependency_identity = f"stim={stim.__version__}; numpy={np.__version__}; machine={platform.machine()}"
    validate = staticmethod(validate)
    estimate = staticmethod(estimate)
    execute = staticmethod(_execute)

    @staticmethod
    def verify(circuit, shots, seed, result):
        """Deterministic replay, not an independent mathematical oracle."""
        replay = _execute(circuit, shots, seed)
        return {"passed": replay == result, "independent": False,
                "scope": "deterministic replay with fixed Stim version, machine and chunking; not independent correctness"}
