"""Existing full-size syndrome table, local fault changes, native delta update."""
from pathlib import Path
import sys,ctypes,time,json,hashlib,os
import numpy as np
from fractions import Fraction
HERE=Path(__file__).resolve().parent
from execution_bench import circuits
from axiom_gtc.qwp_signed_posterior import IncrementalWalsh,ratio_kernel
def native(lib):
    fn=ctypes.CDLL(str(Path(lib).resolve())).qwp_xor_delta
    d=np.ctypeslib.ndpointer(np.float64,flags="C_CONTIGUOUS");u=np.ctypeslib.ndpointer(np.uint32,flags="C_CONTIGUOUS")
    fn.argtypes=[d,d,ctypes.c_size_t,u,d,ctypes.c_size_t];fn.restype=ctypes.c_int
    return fn
def apply(fn,a,m,p):
    if a.ndim!=1 or m.ndim!=1 or p.shape!=m.shape:raise ValueError("kernel")
    b=np.empty_like(a)
    if fn(a,b,len(a),m,p,len(p)):raise ValueError("native kernel")
    return b
def run(lib,out,mixed=False):
    fn=native(lib);rows=[]
    for b,ll,n in circuits():
        w=IncrementalWalsh(n,ll);start=w.transform(1);state=start;cur=list(ll)
        # Frozen first 8 nontrivial local perturbations across ECR/readout:
        # order determined by signature extraction, no heldout error labels.
        eligible=[i for i,l in enumerate(ll) if any(m for m,p in l) and sum(p for _,p in l)*Fraction(6,5)<Fraction(1,2)]
        edits=eligible[:8]
        if mixed:
            ranked=sorted(eligible,key=lambda i:(-len(ratio_kernel(ll[i],[(m,p*Fraction(6,5)) for m,p in ll[i]],n)[0]),i))
            edits=ranked[:4]+[i for i in eligible if i not in ranked[:4]][:4]
        rt=0.;dt=0.;max_error=0.;max_risk=0.;kernels=[];disagreements=0
        for i in edits:
            old=cur[i];new=[(m,p*Fraction(6,5)) for m,p in old]
            t=time.perf_counter();mask,k=ratio_kernel(old,new,n);state=apply(fn,state,mask,k);dt+=time.perf_counter()-t;kernels.append(len(k))
            w.patch([(old,new,1)]);cur[i]=new
            t=time.perf_counter();reference=w.transform(1);rt+=time.perf_counter()-t
            max_error=max(max_error,float(np.max(abs(state-reference))))
            max_risk=max(max_risk,abs(float(np.abs(state).sum()-np.abs(reference).sum()))/2)
            disagreements+=int(np.sum(((state<0)!=(reference<0))&(np.abs(reference)>1e-12)))
            del reference
        assert max_error<1e-10 and max_risk<1e-8 and disagreements==0
        rows.append(dict(basis=b,states=len(state),edits=len(edits),kernel_sizes=kernels,full_rebuild_seconds=rt,native_delta_seconds=dt,max_mass_error=max_error,max_risk_error=max_risk,nontrivial_decision_disagreements=disagreements,omp_threads=os.environ.get("OMP_NUM_THREADS"),initial_sha256=hashlib.sha256(start.tobytes()).hexdigest()))
        print(rows[-1],flush=True);out.write_text(json.dumps(rows,indent=2))
if __name__=="__main__":
    mixed="--mixed" in sys.argv
    run(sys.argv[1],HERE/"evidence"/("full-delta-mixed.json" if mixed else "full-delta.json"),mixed)
