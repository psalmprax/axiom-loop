"""Fair fusion comparison: runtime, flat exact LUT, and dense numeric 2x2.
All three precompose the same gate words before execution.
"""
import json,time,resource,os
from pathlib import Path
import numpy as np
from axiom_loop.vqc.memory import VirtualMemory,PRODUCT
from benchmark import GATES,timed,explicit_apply
N=10_000_000
def main():
    m=VirtualMemory(N);l=m.allocate(0,N,1)
    dense=np.zeros((N,2),dtype=np.complex128);dense[:,0]=1
    flat=np.zeros(N,dtype=np.uint8)
    native_flat=np.zeros(N,dtype=np.uint8)
    # six states in six approximately equal contiguous groups.
    prep=[(),("X",),("H",),("X","H"),("H","S"),("X","H","S")]
    b=np.linspace(0,N,7,dtype=int)
    for i,gs in enumerate(prep):
        a,c=map(int,b[i:i+2])
        for g in gs:m.apply(l,g,a,c-a);explicit_apply(dense[a:c],g);flat[a:c]=PRODUCT[g][flat[a:c]];native_flat[a:c]=PRODUCT[g][native_flat[a:c]]
    # compose fresh per trial, all baselines include composition overhead.
    matrices={"H":np.array([[1,1],[1,-1]],complex)*2**-.5,"X":np.array([[0,1],[1,0]],complex),"Z":np.diag([1,-1]).astype(complex),"S":np.diag([1,1j]),"SDG":np.diag([1,-1j])}
    def fv():return m.apply_sequence(l,list(GATES))
    def fl():
        q=np.arange(6,dtype=np.uint8)
        for g in GATES:q=PRODUCT[g][q]
        flat[:]=q[flat]
    def fn():
        q=np.arange(6,dtype=np.uint8)
        for g in GATES:q=PRODUCT[g][q]
        if np.any(native_flat>=6):raise ValueError("state")
        m.native.apply_prevalidated(native_flat,q)
    def fd():
        a=np.eye(2,dtype=complex)
        for g in GATES:a=matrices[g]@a
        for i in range(0,N,65536):
            v=dense[i:i+65536];v[:]=v@a.T
    fns={"vqc_fused":fv,"flat_lut_fused":fl,"dense_product_fused":fd}
    if m.native:fns["flat_native_fused"]=fn
    times={k:[] for k in fns}
    for t in range(5):
        ks=list(fns);ks=ks[t%len(ks):]+ks[:t%len(ks)]
        for k in ks:_,sec=timed(fns[k]);times[k].append(sec)
    bloch=np.array([[0,0,1],[0,0,-1],[1,0,0],[-1,0,0],[0,1,0],[0,-1,0]],float)
    err=0.;mismatch=0
    for p,s in m._checked(l):
        a=p*m.page_size+s.start;z=dense[a:p*m.page_size+s.stop];u=m.pages[p].state[s];ab=z[:,0].conj()*z[:,1]
        err=max(err,float(np.max(abs(np.stack((2*ab.real,2*ab.imag,abs(z[:,0])**2-abs(z[:,1])**2),axis=1)-bloch[u]))))
        mismatch+=int(np.count_nonzero(flat[a:a+len(u)]!=u))
        if m.native:assert np.array_equal(native_flat[a:a+len(u)],u)
    assert err<1e-12 and mismatch==0
    out=dict(qubits=N,logical_gates_per_trial=len(GATES)*N,trials=5,seconds=times,median_seconds={k:float(np.median(v)) for k,v in times.items()},max_bloch_error=err,flat_disagreements=mismatch,full_sweep=N,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,threads=os.environ.get("OPENBLAS_NUM_THREADS"),native=bool(m.native))
    (Path(__file__).parent/("evidence/fused-native-cpu.json" if m.native else "evidence/fused-cpu.json")).write_text(json.dumps(out,indent=2)+"\n");print(out)
if __name__=="__main__":main()
