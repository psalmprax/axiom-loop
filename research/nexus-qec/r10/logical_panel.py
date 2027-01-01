"""Parity-checked BP/OSD decoding of modeled noisy live logical computation."""
import argparse,json,sys
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from ldpc import BpOsdDecoder
from campaign import ideal_grid
from topology import ROOT
from hardware import physical,upper95
sys.path.insert(0,str(ROOT/"r7"))
from logical import circuit

def trial(word,b,shots):
    c,res=physical(circuit(word,b,True),ideal_grid())
    dem=c.detector_error_model(approximate_disjoint_errors=True).flattened()
    ops=[i for i in dem if i.type=="error"]
    h=np.zeros((dem.num_detectors,len(ops)),dtype=np.uint8)
    o=np.zeros((dem.num_observables,len(ops)),dtype=np.uint8)
    p=[]
    for j,i in enumerate(ops):
        p.append(i.args_copy()[0])
        for t in i.targets_copy():
            if t.is_relative_detector_id():h[t.val,j]^=1
            if t.is_logical_observable_id():o[t.val,j]^=1
    bp=BpOsdDecoder(csr_matrix(h),channel_probs=p,max_iterations=20)
    seed=20270501+(b=="z")
    ds,obs=c.compile_detector_sampler(seed=seed).sample(shots,separate_observables=True)
    fail=invalid=0
    for s,y in zip(ds,obs):
        x=bp.decode(s.astype(np.uint8))
        if not np.array_equal(h@x%2,s):
            invalid+=1;fail+=1
        else:fail+=int(np.any(o@x%2!=y))
    return dict(word=word,basis=b,shots=shots,seed=seed,failures=fail,invalid_syndromes=invalid,upper95=upper95(fail,shots),resources=res,dem_columns=len(ops))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--shots",type=int,default=1024)
    a=p.parse_args();rows=[]
    for w in ("0102010","2020"):
        for b in "xz":
            rows.append(trial(w,b,a.shots));print(rows[-1],flush=True)
            a.out.write_text(json.dumps(dict(scope="Offline synthetic direct grid; approximate independent DEM for BP-OSD, actual categorical noise samples; parity-checked; not QPU",rows=rows),indent=2)+"\n")
