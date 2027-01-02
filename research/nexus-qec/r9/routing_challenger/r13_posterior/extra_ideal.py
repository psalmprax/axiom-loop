"""Independent ideal verification of selected swap-1-2 common layout."""
import json,sys
from pathlib import Path
from qiskit import qpy
from qiskit_aer import AerSimulator
import stim,numpy as np
from snapshot import HERE,audit_counts,check_target,build_target
from routed_stim import convert
out=Path(sys.argv[1]);rows={}
for b in 'xz':
 with (out/f'extra-swap-1-2-{b}.qpy').open('rb') as f:qc,=qpy.load(f)
 src=stim.Circuit((HERE.parent/'r13/binaries'/f'rot-13-0-0-{b}.stim').read_text())
 assert check_target(qc,build_target())
 assert qc.count_ops()['measure']==src.num_measurements
 r=audit_counts(src,AerSimulator(method='stabilizer',max_parallel_threads=1).run(qc,shots=4096,seed_simulator=257039+(b=='z')).result().get_counts())
 assert r['raw_syndrome_shots']==r['raw_observable_flips']==0
 c=convert(qc,src);ideal=c.without_noise();ideal.detector_error_model()
 d,o=ideal.compile_detector_sampler(seed=82211).sample(4096,separate_observables=True)
 assert not np.any(d) and not np.any(o)
 rows[b]=dict(aer=r,stim_ideal_shots=4096,detector_mismatch=0,observable_mismatch=0)
(out/'extra-ideal.json').write_text(json.dumps(rows,indent=2)+'\n')
