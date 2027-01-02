"""All-to-all CNOT synthesis. Run with Python 3.12 and qiskit==2.6.3."""
from functools import lru_cache
from itertools import permutations
from random import Random
from time import perf_counter


def matrix(n, gates):
    rows = [1 << i for i in range(n)]
    for a, b in gates:
        if type(a) is not int or type(b) is not int or not (0 <= a < n and 0 <= b < n and a != b):
            raise ValueError("invalid CNOT")
        rows[b] ^= rows[a]
    return tuple(rows)


@lru_cache(maxsize=3)
def shortest(n):
    if not 2 <= n <= 4:
        raise ValueError("exact table limited to 2..4 wires")
    identity = matrix(n, ())
    paths = {identity: ()}
    queue = [identity]
    for key in queue:
        for a, b in permutations(range(n), 2):
            rows = list(key)
            rows[b] ^= rows[a]
            nxt = tuple(rows)
            if nxt not in paths:
                paths[nxt] = paths[key] + ((a, b),)
                queue.append(nxt)
    return paths


def eliminate(rows, order):
    rows = list(rows)
    gates = []

    def add(a, b):
        rows[b] ^= rows[a]
        gates.append((a, b))

    active = set(order)
    for i in order:
        bit = 1 << i
        if not rows[i] & bit:
            source = min((j for j in active if rows[j] & bit),
                         key=lambda j: ((rows[i] ^ rows[j]).bit_count(), j))
            add(source, i)
        # Clear pivot column, first canceling shared tails when profitable.
        others = [j for j in order if j != i and rows[j] & bit]
        while others:
            j = others.pop()
            candidates = [i] + [k for k in others if k in active]
            source = min(candidates, key=lambda k: (rows[j] ^ rows[k]).bit_count())
            add(source, j)
        active.remove(i)
    if rows != [1 << i for i in range(len(rows))]:
        raise ArithmeticError("elimination failed")
    return tuple(reversed(gates))


def compile_cnot(n, gates, trials=16):
    if type(n) is not int or not 2 <= n <= 64 or type(trials) is not int or not 1 <= trials <= 64:
        raise ValueError("budget")
    gates = tuple(gates)
    target = matrix(n, gates)
    if n <= 4:
        return shortest(n)[target]
    # Equal CNOTs cancel through any intervening commuting gates.
    stack = []
    for a, b in gates:
        for j in range(len(stack)-1, -1, -1):
            c, d = stack[j]
            if a == c and b == d:
                stack.pop(j)
                break
            if a == d or b == c:
                stack.append((a, b))
                break
        else:
            stack.append((a, b))
    best = tuple(stack)
    rng = Random(23)
    for dual in (False, True):
        base = (tuple(sum(((r >> j) & 1) << i for i, r in enumerate(target))
                      for j in range(n)) if dual else target)
        order = list(range(n))
        for _ in range(trials):
            candidate = eliminate(base, order)
            if dual:
                candidate = tuple((b, a) for a, b in reversed(candidate))
            if len(candidate) < len(best):
                best = candidate
            rng.shuffle(order)
    if matrix(n, best) != target:
        raise ArithmeticError("equivalence")
    return best


def verify(n, gates):
    # Independent simulation on each basis vector, sufficient by linearity.
    result = []
    for j in range(n):
        x = 1 << j
        for a, b in gates:
            if x & (1 << a):
                x ^= 1 << b
        result.append(x)
    return result


def benchmark(n, cases, sparse=False):
    import numpy as np
    from qiskit.synthesis import synth_cnot_count_full_pmh

    edges = list(permutations(range(n), 2))
    total = [0, 0, 0]
    times = [0., 0.]
    wins = ties = 0
    for seed in range(1000, 1000 + cases):
        rng = Random(seed)
        source = tuple(rng.choice(edges) for _ in range(2*n if sparse else max(48, 4*n*n)))
        start = perf_counter()
        ours = compile_cnot(n, source)
        times[0] += perf_counter() - start
        start = perf_counter()
        mat = np.array([[bool(v & (1 << i)) for i in range(n)]
                        for v in matrix(n, source)])
        q = min((synth_cnot_count_full_pmh(mat.copy(), section_size=k)
                 for k in [None, *range(1, min(n, 6)+1)]), key=lambda qc: qc.size())
        times[1] += perf_counter() - start
        if set(q.count_ops()) - {"cx"}:
            raise ArithmeticError("unsupported comparator gate")
        ref = [tuple(q.find_bit(x).index for x in op.qubits) for op in q.data]
        if verify(n, ours) != verify(n, source) or verify(n, ref) != verify(n, source):
            raise ArithmeticError((n, seed))
        ref = min((source, ref), key=len)
        for i, sequence in enumerate((source, ours, ref)):
            total[i] += len(sequence)
        wins += len(ours) < len(ref)
        ties += len(ours) == len(ref)
    print("sparse" if sparse else "dense", n, cases, total, times, wins, ties, flush=True)
    return total


if __name__ == "__main__":
    for width in (3, 4, 6, 8, 12, 16, 24, 32):
        counts = benchmark(width, 256 if width == 3 else 32)
        if width == 3 and counts[1] != 850:
            raise ArithmeticError("R22 reference mismatch")
        if width >= 6:
            benchmark(width, 32, sparse=True)
