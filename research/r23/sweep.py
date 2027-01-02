"""Native fixed-layout CX synthesis. Build libsweep.so before import."""
import ctypes as c
from pathlib import Path
from connected import graph, matrix, depth

_route = c.CDLL(str(Path(__file__).with_name('libsweep.so').resolve())).route
_route.argtypes = [c.c_int, c.POINTER(c.c_uint64), c.POINTER(c.c_uint64),
                   c.POINTER(c.c_int), c.c_int, c.c_int]
_route.restype = c.c_int


def compile_sweep(n, gates, edges, objective='count'):
    if objective not in ('count','depth'):
        raise ValueError('objective')
    adj = graph(n, edges)
    source = tuple((a,b) for a,b in gates)
    target = matrix(n,source)
    rows = c.c_uint64*n
    masks = rows(*(sum(1<<j for j in neighbors) for neighbors in adj))
    buf = (c.c_int*(2*n*(n-1)))()
    count = _route(n,masks,rows(*target),buf,len(buf),objective=='depth')
    if count == -1:
        raise ValueError('invalid graph or matrix')
    if count < 0:
        raise ArithmeticError(count)
    result = tuple(divmod(x,64) for x in buf[:count])
    if all(b in adj[a] for a,b in source):
        def score(g):
            pair = len(g),depth(n,g)
            return pair if objective=='count' else pair[::-1]
        return min((source,result),key=score)
    return result


def line_portfolio(n, gates):
    """Minimum depth among native sweeps and eight KMS orientations on 0..n-1."""
    import numpy as np
    from qiskit.synthesis import synth_cnot_depth_line_kms
    source = tuple((a,b) for a,b in gates)
    best = compile_sweep(n,source,[(i,i+1) for i in range(n-1)],'depth')
    target = matrix(n,source)
    score = depth(n,best),len(best)
    for inverse in (False,True):
        rows = matrix(n,source[::-1]) if inverse else target
        mat = np.array([[bool(v & (1<<i)) for i in range(n)] for v in rows])
        for transpose in (False,True):
            base = mat.T if transpose else mat
            for mirror in (False,True):
                arg = base[::-1,::-1] if mirror else base
                q = synth_cnot_depth_line_kms(arg.copy())
                if (q.depth(),q.size()) >= score:
                    continue
                if set(q.count_ops())-{'cx'}:
                    raise ArithmeticError('unsupported KMS gate')
                ids = {w:n-1-i if mirror else i for i,w in enumerate(q.qubits)}
                ops = tuple(tuple(ids[w] for w in op.qubits) for op in q.data)
                if transpose:
                    ops = tuple((b,a) for a,b in ops)
                if inverse != transpose:
                    ops = ops[::-1]
                if matrix(n,ops)!=target or any(abs(a-b)!=1 for a,b in ops):
                    raise ArithmeticError('invalid orientation')
                best = ops
                score = depth(n,best),len(best)
    return best
