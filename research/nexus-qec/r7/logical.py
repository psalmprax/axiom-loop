"""Remote logical CX on three rotated patches. Block 1 carries unknown data."""
from pathlib import Path
import sys
import hashlib
from collections import Counter, deque
import numpy as np
import stim
import pymatching

if not __debug__:
    raise RuntimeError("The archived verification dependencies require assertions")
ROOT = Path(__file__).resolve().parents[1]
R5 = ROOT / "qos-nexus-qec-r5"
_saved_sys_path = list(sys.path)
try:
    for folder in [R5/"gate", R5/"extraction", ROOT/"qos-nexus-qec-r6/certificate",
                   ROOT/"qos-nexus-qec-r2/circuit"]:
        sys.path.insert(0, str(folder))
    from bell import patch
    from independent import propagate
    from schedule import noisy
finally:
    sys.path[:] = _saved_sys_path

EDGES = ((0, 1), (1, 0), (1, 2), (2, 1))
SWAP_ROUTE = "0102010"
IDENTITY = (1, 2, 4)
GOAL = (1, 2, 5)


def action(word, initial=IDENTITY):
    rows = list(initial)
    for symbol in word:
        if symbol not in "0123":
            raise ValueError("non-local generator")
        i, j = EDGES[int(symbol)]
        rows[j] ^= rows[i]
    return tuple(rows)


def shortest(target=GOAL):
    """Enumerate the Cayley graph in nondecreasing CX count, including ties."""
    queue = deque([(IDENTITY, "")])
    seen = {IDENTITY: 0}
    wins = []
    while queue:
        rows, word = queue.popleft()
        if rows == target:
            wins.append(word)
        if wins and len(word) >= len(wins[0]):
            continue
        for sym in "0123":
            nxt = action(sym, rows)
            if seen.setdefault(nxt, len(word)+1) == len(word)+1:
                queue.append((nxt, word+sym))
    if not wins:
        raise ValueError("unreachable linear map")
    return wins


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def circuit(word, basis, native, bits=0, distance=3):
    require(action(word) == GOAL and basis in ("x", "z"), "wrong function")
    coords, data, anc, xs, layers, logical = patch(distance)
    stride = max(coords)+1
    blocks = range(3)
    c = stim.Circuit()

    def ids(j, qs):
        return [q+j*stride for q in qs]

    def detector(*indices):
        c.append("DETECTOR", [stim.target_rec(k-c.num_measurements) for k in indices])

    for j in blocks:
        for q, (x, y) in coords.items():
            c.append("QUBIT_COORDS", ids(j, [q]), [x+j*(2*distance+2), y])
        c.append("RX" if basis == "x" else "R", ids(j, data))
        for q in anc:
            c.append("RX" if native and q in xs else "R", ids(j, [q]))
    c.append("TICK")
    if bits:
        # Ideal sign flips for independent truth-table tests only.
        for j in blocks:
            if bits >> j & 1:
                c.append("Z" if basis == "x" else "X", ids(j, logical["z" if basis == "x" else "x"]))
        c.append("TICK")
    last = {}
    gates = [None]*distance + [EDGES[int(s)] for s in word] + [None]*(distance-1)
    for gate in gates:
        if gate:
            c.append("CX", [q+j*stride for q in data for j in gate])
            c.append("TICK")
        for layer in (layers if native else [None, *layers, None]):
            c.append("H" if layer is None else "CX",
                     [v for j in blocks for v in ids(j, sorted(xs) if layer is None else layer)])
            c.append("TICK")
        new = {}
        for j in blocks:
            for q in anc:
                new[j,q] = c.num_measurements
                c.append("MRX" if native and q in xs else "MR", ids(j,[q]))
        for j in blocks:
            for q in anc:
                if not last:
                    if (q in xs) == (basis == "x"):
                        detector(new[j,q])
                    continue
                prev = [last[j,q]]
                if gate:
                    dest, src = gate if q in xs else gate[::-1]
                    if j == dest:
                        prev.append(last[src,q])
                detector(new[j,q], *prev)
        last = new
        c.append("TICK")
    for j in blocks:
        k = c.num_measurements
        c.append("MX" if basis == "x" else "M", ids(j, data))
        final = dict(zip(data, range(k, c.num_measurements)))
        for q in anc:
            if (q in xs) == (basis == "x"):
                x, y = coords[q]
                detector(last[j,q], *(final[v] for v in data
                                      if abs(coords[v][0]-x) == abs(coords[v][1]-y) == 1))
        c.append("OBSERVABLE_INCLUDE",
                 [stim.target_rec(final[q]-c.num_measurements) for q in logical[basis]], [j])
    return c


def truth(word, basis, native):
    # Raw logical readouts, without subtracting Stim's reference sample.
    for bits in range(8):
        c = circuit(word, basis, native, bits)
        c.detector_error_model()
        a = c.compile_sampler(seed=790+bits).sample(16)
        obs = []
        offset = 0
        for inst in c:
            offset += inst.num_measurements
            if inst.name == "OBSERVABLE_INCLUDE":
                cols = [offset+t.value for t in inst.targets_copy()]
                obs.append(a[:, cols].sum(axis=1) % 2)
        obs = np.array(obs)
        expected = bits ^ ((bits & 1) << 2 if basis == "z" else (bits & 4) >> 2)
        require(np.all(obs.T @ [1,2,4] == expected), "raw logical truth table")


def single_faults(c):
    """Stim full joint labels, independently checked with all seven parity projections."""
    n = c.num_detectors
    require(c.num_observables == 3, "missing lane")
    hist = Counter()
    table = {0: 0}
    for fault in c.explain_detector_error_model_errors():
        key = 0
        for term in fault.dem_error_terms:
            t = term.dem_target
            key ^= 1 << (t.val if t.is_relative_detector_id() else n+t.val)
        sig, label = key % (1 << n), key >> n
        require(table.setdefault(sig, label) == label, "ambiguous single fault")
        hist[key] += len(fault.circuit_error_locations)
    totals = []
    for mask in range(1,8):
        part = stim.Circuit()
        for inst in c:
            if inst.name != "OBSERVABLE_INCLUDE":
                part.append(inst)
            elif mask >> int(inst.gate_args_copy()[0]) & 1:
                part.append("OBSERVABLE_INCLUDE", inst.targets_copy(), [0])
        predicted = propagate(part)
        totals.append(sum(predicted.values()))
        marginal = Counter()
        for key, count in hist.items():
            k = key % (1 << n) | ((((key >> n) & mask).bit_count() & 1) << n)
            marginal[k] += count
        marginal[0] += totals[-1]-sum(hist.values())
        require(marginal == predicted and marginal[0] >= 0, "backwards signature mismatch")
    require(len(set(totals)) == 1, "fault cardinality")
    return {k.to_bytes((n+7)//8, "little"): v for k,v in table.items()}, totals[0]


def run(word, basis, native, shots, seed):
    truth(word, basis, native)
    c, resources = noisy(circuit(word, basis, native))
    lookup, count = single_faults(c)
    model = c.detector_error_model(decompose_errors=True, ignore_decomposition_failures=True)
    graph = stim.DetectorErrorModel()
    dropped = 0
    for op in model.flattened():
        if op.type == "error":
            size = 0
            invalid = False
            for t in op.targets_copy():
                if t.is_separator():
                    invalid |= size not in (1, 2)
                    size = 0
                elif t.is_relative_detector_id():
                    size += 1
            if invalid or size not in (1, 2):
                dropped += 1
                continue
        graph.append(op)
    decoder = pymatching.Matching.from_detector_error_model(graph, enable_correlations=True)
    ds, obs = c.compile_detector_sampler(seed=seed).sample(shots, separate_observables=True,
                                                          bit_packed=True)
    pred = decoder.decode_batch(ds, bit_packed_shots=True, bit_packed_predictions=True,
                                enable_correlations=True)
    require(pred.shape == obs.shape == (shots, 1), "output lanes")
    standard = int((pred != obs).sum())
    for i, row in enumerate(ds):
        pred[i,0] = lookup.get(row.tobytes(), pred[i,0])
    resources.update(qubits=len(c.get_final_qubit_coordinates()), logical_cx=len(word))
    return dict(resources=resources, shots=shots, fails=int((pred != obs).sum()),
                matching_only_fails=standard, omitted_fallback_terms=dropped,
                single_fault_alternatives=count, unique_table_rows=len(lookup),
                circuit_sha256=hashlib.sha256(str(c).encode()).hexdigest(),
                sample_sha256=hashlib.sha256(ds.tobytes()+obs.tobytes()+pred.tobytes()).hexdigest())
