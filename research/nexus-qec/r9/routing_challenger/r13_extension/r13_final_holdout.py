"""Fresh untouched comparison of final 18-site challenger versus original
R13 rot-13-0-0 only; freeze seeds before testing. No promotion claimed."""
from pathlib import Path
import json
from qiskit import qpy
# Import common definitions without replaying prior scripts.
src=Path(__file__).with_name('r13_exact_3q.py').read_text().split('results={}')[0]
src=src.replace('seed=6946213+100','seed=7582391+100').replace('137251+int','137257+int').replace('seed=82179','seed=82183')
exec(src)
d={}
for b in 'xz':
    qc,s=read('rot-13-0-0',b)
    with (out/f'rot-13-0-0-{b}-exact3.qpy').open('rb') as f:qc2,=qpy.load(f)
    d[b]=dict(baseline=metric(qc),candidate=metric(qc2),baseline_noise=evaluate(qc,s,b),candidate_noise=evaluate(qc2,s,b))
    print(b,d[b],flush=True)
(out/'r13-final-heldout.json').write_text(json.dumps(d,indent=2)+'\n')
