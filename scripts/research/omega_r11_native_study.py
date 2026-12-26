"""Actual CPU packed kernel, independently checked against basis contraction."""
import argparse,ctypes as ct,json,statistics,time
from pathlib import Path
import numpy as np
from axiom_gtc.omega_tensor_roadmap import alternate_tower_terms,packed_bilinear
from scientia_x.omega_field_isotopy import discover
from apedp_dyn.omega_field_isotopy_certificate import verify_terms
from omega_discovery_tensor_study import dense
def run(lib,models,output):
    c=ct.CDLL(str(lib.resolve()));ptr=np.ctypeslib.ndpointer(np.uint32,flags='C_CONTIGUOUS')
    for f in (c.omega_r11_scalar,c.omega_r11_dispatch):f.argtypes=[ptr,ct.c_size_t,ptr,ptr,ct.c_size_t,ptr]
    c.omega_r11_scalar.restype=None;c.omega_r11_dispatch.restype=ct.c_int;c.omega_r11_avx512_available.restype=ct.c_int
    available=bool(c.omega_r11_avx512_available());rows=[];seen=set()
    for model in json.loads(models.read_text()):
        T=model['model']['tensor'];n=len(T)
        if n in seen:continue
        seen.add(n);terms=alternate_tower_terms(discover(T));verify_terms(T,terms);m=np.array(terms,np.uint32);T=np.asarray(T,np.uint32);rng=np.random.default_rng(n+3198)
        for size in (31,128,512,2048,8193):
            a,b=rng.integers(0,1<<n,(2,size),dtype=np.uint32);ref=dense(T,a,b);buf=np.empty(size,np.uint32);buf2=np.empty(size,np.uint32)
            def scalar():c.omega_r11_scalar(m,len(m),a,b,size,buf);return buf
            def native():
                route=c.omega_r11_dispatch(m,len(m),a,b,size,buf2)
                if route!=int(available):raise ValueError('route mismatch')
                return buf2
            def numpy():return packed_bilinear(n,terms,a,b)
            funcs={'scalar':scalar,'native':native,'numpy':numpy};times={k:[] for k in funcs}
            for repeat in range(13):
                for k in list(funcs)[::(-1 if repeat%2 else 1)]:
                    t=time.perf_counter_ns();actual=funcs[k]();times[k].append(time.perf_counter_ns()-t)
                    if not np.array_equal(actual,ref):raise ValueError('parity')
            med={k:statistics.median(v) for k,v in times.items()}
            rows.append({'degree':n,'batch':size,'rank':len(terms),'median_ns':med,'scalar_over_dispatch':med['scalar']/med['native'],'numpy_over_dispatch':med['numpy']/med['native'],'exact_outputs':size,'repeats':13})
    output.write_text(json.dumps({'hardware':'CPU','actual_avx512_vpopcntdq_dispatch':available,'gpu_tested':False,'rows':rows,'scope':'prepacked native call; numpy term setup included; no end-to-end accelerator claim'},indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('library',type=Path);p.add_argument('models',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.library,a.models,a.output)
