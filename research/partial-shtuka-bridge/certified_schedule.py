"""Deterministic sharded schedule search with an independent symbolic gate checker."""
from concurrent.futures import ProcessPoolExecutor
from itertools import chain
import argparse
import json
from random import Random
import time

from reversible_field import reference
from tower_circuit import CONFIG, tensor, bits, multiply, inverse, execute


def certify(n, gates):
    # Input wires are exact linear forms. Each target is a bilinear form
    # followed by n independent coefficients for the dirty XOR target.
    x = [1 << i for i in range(n)]
    y = x.copy()
    z = [1 << (n*n+i) for i in range(n)]
    for gate in gates:
        if len(set(gate)) != len(gate) or not all(0 <= i < 3*n for i in gate):
            raise ValueError("invalid operands")
        if len(gate) == 2:
            a, b = gate
            if a//n != b//n:
                raise ValueError("cross-register CNOT")
            reg = (x, y, z)[a//n]
            reg[b % n] ^= reg[a % n]
        elif len(gate) == 3:
            a, b, t = gate
            if not (a < n <= b < 2*n <= t):
                raise ValueError("invalid product")
            z[t-2*n] ^= sum(y[b-n] << (n*i) for i in bits(x[a]))
        else:
            raise ValueError("unsupported operation")
    if x != [1 << i for i in range(n)] or y != x:
        raise ValueError("input not restored")
    expected = [1 << (n*n+i) for i in range(n)]
    for i in range(n):
        for j in range(n):
            for k in bits(reference(1 << i, 1 << j, n, CONFIG[n][0])):
                expected[k] |= 1 << (n*i+j)
    if z != expected:
        raise ValueError("bilinear or dirty-target mismatch")


def schedule(n, seed):
    rng = Random(seed)
    order = list(range(n))
    if seed:
        rng.shuffle(order)
    # Pivots remain fixed within a group. Neighboring parity changes
    # on the same pivot commute and cancel on their common support.
    groups = {}
    for m, v in tensor(n):
        i = next(i for i in order if m >> i & 1)
        k = next(i for i in order if v >> i & 1)
        groups.setdefault((i, k), []).append((m ^ (1 << i), v ^ (1 << k)))
    for (i, k), group in groups.items():
        m = v = 0
        while True:
            def distance(pair):
                a, b = pair
                return 2*(m ^ a).bit_count() + (v ^ b).bit_count(), a, b
            a, b = min(group, key=distance) if group else (0, 0)
            for j in bits(m ^ a):
                yield j, i
                yield n+j, n+i
            for j in bits(v ^ b):
                yield 2*n+k, 2*n+j
            if not group:
                break
            yield i, n+i, 2*n+k
            group.remove((a, b))
            m, v = a, b


def shard(args):
    n, start, stop, stride = args
    before = time.process_time_ns()
    rows = []
    for seed in range(start, stop, stride):
        gates = list(schedule(n, seed))
        certify(n, gates)
        rows.append((len(gates), seed))
    return rows, time.process_time_ns()-before


def search(n, trials=16, workers=1):
    if not 1 <= workers <= trials:
        raise ValueError("invalid partition")
    started = time.monotonic_ns()
    parent = time.process_time_ns()
    baseline = list(multiply(n, 0, n, 2*n))
    certify(n, baseline)
    args = [(n, i, trials, workers) for i in range(workers)]
    if workers == 1:
        parts = [shard(args[0])]
    else:
        with ProcessPoolExecutor(workers) as pool:
            parts = list(pool.map(shard, args))
    results = list(chain.from_iterable(p[0] for p in parts))
    if sorted(row[1] for row in results) != list(range(trials)):
        raise ValueError("missing or duplicate seed")
    size, seed = min(results + [(len(baseline), -1)])
    winner = baseline if seed == -1 else list(schedule(n, seed))
    certify(n, winner)
    ccx = sum(len(g) == 3 for g in winner)
    # Recompile the full compute-copy-uncompute circuit and exercise all
    # its registers, including the dirty destination and zero input.
    oracle = inverse(n, winner)
    rng = Random(501)
    for x in [0, 1, (1 << n)-1] + [rng.getrandbits(n) for _ in range(64)]:
        target = rng.getrandbits(n)
        state = execute(oracle, x | (target << n))
        if state >> (2*n) or (state & ((1 << n)-1)) != x:
            raise ValueError("dirty scratch or changed input")
        y = (state >> n) ^ target
        if (reference(x, y, n, CONFIG[n][0]) != 1 if x else y != 0):
            raise ValueError("inverse mismatch")
    toffoli = sum(len(g) == 3 for g in oracle)
    return dict(field_degree=n, trials=trials, workers=workers, seed=seed,
                inverse_ccx=toffoli, inverse_cx=len(oracle)-toffoli,
                inverse_qubits=1+max(max(g) for g in oracle), inverse_cases=67,
                cx=size-ccx, ccx=ccx, original_cx=len(baseline)-ccx,
                worker_search_cpu_ns=sum(p[1] for p in parts),
                parent_cpu_ns=time.process_time_ns()-parent,
                worker_time_in_parent=(workers == 1),
                wall_ns=time.monotonic_ns()-started)


def benchmark():
    result = {}
    for n in CONFIG:
        row = search(n)
        assert row["cx"] < row["original_cx"]
        assert row["ccx"] == len(tensor(n))
        gates = list(schedule(n, row["seed"]))
        gates.pop(next(i for i, g in enumerate(gates) if len(g) == 3))
        try:
            certify(n, gates)
        except ValueError as exc:
            if "bilinear" not in str(exc):
                raise
        else:
            raise AssertionError("missing product escaped certification")
        result[n] = row
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=128)
    parser.add_argument("--workers", type=int, default=2)
    opts = parser.parse_args()
    print(json.dumps([search(n, opts.trials, opts.workers) for n in CONFIG], indent=2))
