"""Build native.cpp first. Run this file to replay the fresh panel."""
import ctypes as c
from array import array
from pathlib import Path
from portfolio import compile_cnot, matrix, verify, permutations, Random, perf_counter, lru_cache

_synth = c.CDLL(str(Path(__file__).with_name('libcx.so').resolve())).synth
_synth.argtypes = [c.c_int, c.c_void_p, c.c_int, c.c_char_p, c.c_int, c.c_void_p]
_synth.restype = c.c_int


@lru_cache(maxsize=64)
def orders(n, trials):
    rng = Random(23)
    buf = bytearray()
    for _ in range(2):
        order = list(range(n))
        for _ in range(trials):
            buf.extend(order)
            rng.shuffle(order)
    return bytes(buf)


def compile_native(n, gates, trials=16):
    if type(n) is not int or not 2 <= n <= 64 or type(trials) is not int or not 1 <= trials <= 64:
        raise ValueError("budget")
    if n <= 4:
        return compile_cnot(n, gates, trials)
    buf = array('H')
    for a, b in gates:
        if type(a) is not int or type(b) is not int or not (0 <= a < n and 0 <= b < n and a != b):
            raise ValueError("invalid CNOT")
        buf.append(a*64+b)
    if len(buf) > 2147483647 or buf.itemsize != 2:
        raise ValueError("unsupported buffer")
    ptr = buf.buffer_info()[0]
    size = _synth(n, ptr, len(buf), orders(n, trials), trials, ptr)
    if not 0 <= size <= len(buf):
        raise ArithmeticError(size)
    return tuple(divmod(x, 64) for x in buf[:size])


def pmh(n, gates, tuned):
    import numpy as np
    from qiskit.synthesis import synth_cnot_count_full_pmh
    mat = np.array([[bool(v & (1 << i)) for i in range(n)] for v in matrix(n, gates)])
    options = [None, *range(1, min(n, 6)+1)] if tuned else [None]
    q = min((synth_cnot_count_full_pmh(mat.copy(), section_size=k)
             for k in options), key=lambda qc: qc.size())
    if set(q.count_ops()) - {"cx"}:
        raise ArithmeticError("comparator")
    if q.size() >= len(gates):
        return gates
    return tuple(tuple(q.find_bit(x).index for x in op.qubits) for op in q.data)


def replay():
    import qiskit
    print(qiskit.__version__, "R23, native, tuned PMH, default PMH")
    methods = [compile_cnot, compile_native, lambda n,g: pmh(n,g,True), lambda n,g: pmh(n,g,False)]
    for fn in methods:
        fn(6, ((0,1),))
    for n in (6, 8, 12, 16, 24, 32, 48, 64):
        edges = list(permutations(range(n), 2))
        for length in (2*n, 4*n*n):
            totals = [0]*4
            times = [0.]*4
            wins = ties = 0
            for seed in range(24000, 24012):
                rng = Random(seed)
                gates = tuple(rng.choice(edges) for _ in range(length))
                expected = verify(n, gates)
                sizes = []
                for i, fn in enumerate(methods):
                    start = perf_counter()
                    out = fn(n, gates)
                    times[i] += perf_counter()-start
                    if verify(n, out) != expected:
                        raise ArithmeticError((n, seed, length, i))
                    totals[i] += len(out)
                    sizes.append(len(out))
                if sizes[1] > sizes[0]:
                    raise ArithmeticError("R23 regression")
                wins += sizes[1] < sizes[0]
                ties += sizes[1] == sizes[0]
            print(n, length, totals, times, wins, ties, flush=True)


if __name__ == '__main__':
    replay()
