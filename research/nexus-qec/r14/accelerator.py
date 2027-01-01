"""Actual-device-only CuPy benchmark; CPU fallback is never called GPU."""
from pathlib import Path
import json,time,platform,os
import numpy as np
from full_delta import native,apply
from axiom_gtc.qwp_signed_posterior import ratio_kernel
from fractions import Fraction

def run(lib,output,bits=22,repeats=8):
    if type(bits)is not int or not 1<=bits<=24 or type(repeats)is not int or not 1<=repeats<=100:raise ValueError("budget")
    rng=np.random.default_rng(140029);v=rng.normal(size=1<<bits);v/=np.abs(v).sum()
    old=[(1,Fraction(1,20)),(3,Fraction(1,30)),(1<<bits,Fraction(1,50))];new=[(m,p*Fraction(11,10)) for m,p in old]
    mask,p=ratio_kernel(old,new,bits);fn=native(lib)
    # identical input, kernel, repeats; time actual execution with warm-up
    ref=apply(fn,v,mask,p);t=time.perf_counter()
    for _ in range(repeats):ref=apply(fn,v,mask,p)
    cpu=(time.perf_counter()-t)/repeats
    result=dict(cpu=dict(seconds=cpu,states=len(v),kernel_size=len(mask),repeats=repeats,omp_threads=os.environ.get("OMP_NUM_THREADS"),platform=platform.machine()),gpu=dict(status="unavailable"))
    try:
        import cupy as cp
        count=cp.cuda.runtime.getDeviceCount()
        if count<1:raise RuntimeError("no CUDA device")
        prop=cp.cuda.runtime.getDeviceProperties(0)
        g=cp.asarray(v);gm=cp.asarray(mask);gp=cp.asarray(p)
        kernel=cp.RawKernel(r'''
        extern "C" __global__ void qwp(const double* x,double* out,const unsigned int* m,const double* p,int n,int k) {
            int i=blockDim.x*blockIdx.x+threadIdx.x;
            if(i<n){double a=0.;for(int j=0;j<k;j++)a+=p[j]*x[i^m[j]];out[i]=a;}
        }''',"qwp")
        out=cp.empty_like(g);args=(g,out,gm,gp,np.int32(len(v)),np.int32(len(mask)));grid=((len(v)+255)//256,);block=(256,)
        kernel(grid,block,args);cp.cuda.Stream.null.synchronize()
        a=cp.cuda.Event();z=cp.cuda.Event();a.record()
        for _ in range(repeats):kernel(grid,block,args)
        z.record();z.synchronize();sec=cp.cuda.get_elapsed_time(a,z)/1000/repeats
        # Separate end-to-end including host transfers, not same as kernel latency.
        t=time.perf_counter();cg=cp.asarray(v);co=cp.empty_like(cg);kernel(grid,block,(cg,co,gm,gp,np.int32(len(v)),np.int32(len(mask))));host=cp.asnumpy(co);end=time.perf_counter()-t
        err=float(np.max(abs(host-ref)))
        if err>1e-12:raise ValueError("GPU numerical mismatch")
        name=prop["name"];result["gpu"]=dict(status="measured",device=name.decode() if isinstance(name,bytes) else str(name),kernel_seconds=sec,end_to_end_seconds=end,max_error=err,states=len(v),repeats=repeats)
    except (ImportError,RuntimeError) as e:
        result["gpu"]=dict(status="unavailable",reason=str(e)[:200])
    Path(output).write_text(json.dumps(result,indent=2));return result
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("lib");p.add_argument("--out",type=Path,default=Path(__file__).parent/"evidence/accelerator.json");a=p.parse_args()
    print(json.dumps(run(a.lib,a.out),indent=2))
