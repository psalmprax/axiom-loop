"""Fresh deterministic topology panel. Run with the R24 shared library."""
from random import Random
from time import perf_counter
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.transpiler import CouplingMap
from qiskit.synthesis import synth_cnot_depth_line_kms
from connected import compile_connected, matrix, verify
from native import compile_native


def check(q, source, edges, layout):
    n = q.num_qubits
    if sorted(layout)!=list(range(n)) or set(q.count_ops())-{'cx'}:
        raise ArithmeticError("unexpected output")
    ops = [tuple(q.find_bit(x).index for x in item.qubits) for item in q.data]
    if any((a,b) not in edges for a,b in ops):
        raise ArithmeticError("illegal edge")
    physical = verify(n,ops)
    decoded = [sum(((v>>p)&1)<<i for i,p in enumerate(layout)) for v in physical]
    if decoded != verify(n,source):
        raise ArithmeticError("wrong mapping")
    return len(ops),q.depth()


def circuit(n, ops):
    q = QuantumCircuit(n)
    for a,b in ops:
        q.cx(a,b)
    return q


def panel(kind,n,step):
    edges = {(i,i+1) for i in range(n-1) if kind!='grid' or (i+1)%step}
    if kind=='grid':
        edges.update((i,i+step) for i in range(n-step))
    if kind=='ring':
        edges.add((0,n-1))
    edges |= {(b,a) for a,b in edges}
    cmap = CouplingMap([list(e) for e in sorted(edges)])
    ids = list(range(n))
    methods = ['connected','r24_sabre','raw_sabre']
    if kind=='line':
        methods.append('kms')
    totals = {m:[0,0,0.] for m in methods}
    wins = fallbacks = 0
    for seed in range(251000,251012):
        rng = Random(seed)
        source = [tuple(rng.sample(ids,2)) for _ in range(4*n*n)]
        counts = []
        for method in methods:
            start = perf_counter()
            layout = ids
            if method=='connected':
                q = circuit(n,compile_connected(n,source,edges))
            elif method=='kms':
                mat = np.array([[bool(v & (1<<i)) for i in ids] for v in matrix(n,source)])
                q = synth_cnot_depth_line_kms(mat)
            else:
                ops = compile_native(n,source) if method=='r24_sabre' else source
                from qiskit.transpiler.exceptions import TranspilerError
                for level in (3,1):
                    try:
                        q = transpile(circuit(n,ops),coupling_map=cmap,initial_layout=ids,
                              routing_method='sabre',basis_gates=['cx'],optimization_level=level,
                              seed_transpiler=seed)
                        break
                    except TranspilerError:
                        if level==1:
                            raise
                        fallbacks += 1
                layout = q.layout.final_index_layout()
            elapsed = perf_counter()-start
            count,depth = check(q,source,edges,layout)
            counts.append(count)
            totals[method][0] += count
            totals[method][1] += depth
            totals[method][2] += elapsed
        wins += counts[0] < min(counts[1:])
    print(kind,n,totals,wins,fallbacks,flush=True)


if __name__=='__main__':
    for width,columns in [(6,3),(12,4),(16,4)]:
        for topology in ('line','ring','grid'):
            panel(topology,width,columns)
