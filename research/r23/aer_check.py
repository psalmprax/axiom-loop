"""Cross-check a nonzero basis state with explicit depolarizing channels."""
from pathlib import Path
import json
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import depolarizing_error
from calibrated import Random, profile, candidates, select_exact, failure

sim = AerSimulator(method='density_matrix',max_parallel_threads=1)
for device,(_,new) in json.loads(Path(__file__).with_name('snapshots.json').read_text()).items():
    n = 1+max(a for a,b,r,t in new['edges'])
    cal = profile(n,new['edges'])
    rng = Random(27888+n)
    source = [tuple(rng.sample(range(n),2)) for _ in range(4*n*n)]
    layout,ops = select_exact(n,candidates(n,source,cal),cal)
    q = QuantumCircuit(n)
    word = 13
    for i in range(n):
        if word>>i&1:
            q.x(layout[i])
    for a,b in source:
        word ^= ((word>>a)&1)<<b
    expected = sum(((word>>i)&1)<<layout[i] for i in range(n))
    for a,b in ops:
        q.cx(a,b)
        q.append(depolarizing_error(4*cal[a,b][0]/3,2).to_instruction(),[a,b])
    q.save_probabilities()
    actual = 1-sim.run(q,shots=1).result().data(0)['probabilities'][expected]
    delta = abs(actual-failure(n,ops,cal))
    print(device,actual,delta)
    if not delta<1e-10:
        raise ArithmeticError(device)
