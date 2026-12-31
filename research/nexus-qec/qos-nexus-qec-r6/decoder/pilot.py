import sys,time
from pathlib import Path
HERE=Path(__file__).parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'qos-nexus-qec-r5/decoder-cache'))
from cache_study import *
c=stress_circuit('z',5);loc,*_=catalogue(c,202701030799);ds,o=c.compile_detector_sampler(seed=202701030799).sample(40000,separate_observables=True,bit_packed=True)
q,inv=rows(ds)
for exe in (ROOT/'qos-nexus-qec-r5/decoder-cache/fast_order3',ROOT/'qos-nexus-qec-r6/decoder/sparse_fused'):
 t=time.perf_counter();a,s=call(exe,c.num_detectors,loc,q);print(exe.name,time.perf_counter()-t,s,flush=True)
 if exe.name=='fast_order3':old=a
 else:assert old==a
