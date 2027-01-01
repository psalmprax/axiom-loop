"""Actual-device-only timing including host-device transfers and refinement."""
import json,time,statistics
from pathlib import Path
import numpy as np
from axiom_loop.vqc.hybrid import compile_hybrid
from axiom_loop.vqc.factorized import compile_template,SamplingPlan
from axiom_loop.vqc.hybrid_gpu import device,classify,affine

def timed(f):
    a=f();ts=[]
    for _ in range(9):
        t=time.perf_counter_ns();a=f();ts.append(time.perf_counter_ns()-t)
    return statistics.median(ts)/1e6,a

def run():
    n=40
    gates=[('H',0),('T',0),('H',0)]+[('CX',0,i) for i in range(1,n)]
    distribution=compile_hybrid(n,gates).biased[0]
    plan=SamplingPlan(compile_template(n,[('H',0)]+[('CX',0,i) for i in range(1,n)]).support())
    tape=np.random.default_rng(42).bit_generator.random_raw(250000)
    def cpu_cat():return distribution.decode_tape(tape,np.random.default_rng(77))
    tc,ref=timed(cpu_cat);ta,ar=timed(lambda:plan.sample(tape))
    result=dict(cpu=dict(categorical_ms=tc,affine_ms=ta,words=len(tape)),gpu=dict(status='unavailable'))
    try:cp=device()
    except Exception as e:
        # Discovery failure only. Any actual device execution discrepancy fails.
        result['gpu']['reason']=f'{type(e).__name__}: {e}'
        return result
    tg,v=timed(lambda:classify(distribution,tape,np.random.default_rng(77)))
    ag,w=timed(lambda:affine(plan.support,tape))
    assert np.array_equal(v,ref) and np.array_equal(w,ar)
    prop=cp.cuda.runtime.getDeviceProperties(0);name=prop['name']
    result['gpu']=dict(status='measured',device=name.decode() if isinstance(name,bytes) else str(name),
        categorical_end_to_end_ms=tg,affine_end_to_end_ms=ag,same_tape_discrepancies=0)
    return result

if __name__=='__main__':
    r=run();print(r)
    (Path(__file__).parent/'evidence'/'accelerator.json').write_text(json.dumps(r,indent=2)+'\n')
