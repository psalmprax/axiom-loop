"""Reproducible CPU workload; actual allocations, not namespace-only counters.
Reference is independently coded dense product-state NumPy, plus flat LUT
kernel as an optimized classical comparator. Equal operations and states.
"""
import argparse,gc,json,os,platform,resource,tempfile,time
from pathlib import Path
import numpy as np
from axiom_loop.vqc.memory import VirtualMemory,PRODUCT
from axiom_loop.vqc.execution import exact_job
HERE=Path(__file__).resolve().parent
GATES=("H","S","H","X","SDG","Z","H","S","X","H","Z","SDG")
def timed(f):
    t=time.perf_counter();v=f();return v,time.perf_counter()-t
def explicit_apply(v,gate):
    # Independent mathematical complex amplitudes (no LUT).
    for i in range(0,len(v),65536):
        s=v[i:i+65536];a=s[:,0].copy();b=s[:,1].copy()
        if gate=="H":s[:,0]=(a+b)*2**-.5;s[:,1]=(a-b)*2**-.5
        elif gate=="X":s[:,0]=b;s[:,1]=a
        elif gate=="Z":s[:,1]=-b
        elif gate=="S":s[:,1]=1j*b
        elif gate=="SDG":s[:,1]=-1j*b
        else:raise ValueError("gate")

def main(n,path):
    if n%2 or n<12:raise ValueError("even n >=12")
    m=VirtualMemory(n,max_resident_bytes=256*1024**2)
    l,alloc=timed(lambda:m.allocate(0,n,17));print("allocated",m.stats(),flush=True)
    # Verify generation and ownership of every active address without Python object per slot.
    handles=0;last=0
    for p,s in m._checked(l):
        page=m.pages[p];a=np.arange(p*m.page_size+s.start,p*m.page_size+s.stop,dtype=np.uint64)
        ids=(page.generation[s].astype(np.uint64)<<np.uint64(32))|a
        assert np.all(ids[1:]>ids[:-1]) and int(ids[0])>last
        last=int(ids[-1]);handles+=len(ids)
    assert handles==n and last==l.handle(n-1)
    rng=np.random.default_rng(20270101)
    _,look=timed(lambda:[m.lookup_handle(l.handle(int(i)),17) for i in rng.integers(0,n,10000)])
    # Prepare heterogeneous cohort of all six product states, exercise every qubit.
    bounds=np.linspace(0,n,7,dtype=int)
    prep=[(),("X",),("H",),("X","H"),("H","S"),("X","H","S")]
    v=np.zeros((n,2),dtype=np.complex128);v[:,0]=1
    flat=np.zeros(n,dtype=np.uint8)
    for i,gs in enumerate(prep):
        a,b=map(int,bounds[i:i+2])
        for g in gs:
            m.apply(l,g,a,b-a);explicit_apply(v[a:b],g);flat[a:b]=PRODUCT[g][flat[a:b]]
    # Time each kernel across identical sequence, include VQC validation cost.
    times={k:[] for k in ("vqc","dense_product","flat_lut")}
    for trial in range(3):
        funcs={"vqc":lambda:[m.apply(l,g) for g in GATES],
               "dense_product":lambda:[explicit_apply(v,g) for g in GATES],
               "flat_lut":lambda:[flat.__setitem__(slice(None),PRODUCT[g][flat]) for g in GATES]}
        for k in list(funcs)[trial:]+list(funcs)[:trial]:
            _,t=timed(funcs[k]);times[k].append(t)
    bloch=np.array([[0,0,1],[0,0,-1],[1,0,0],[-1,0,0],[0,1,0],[0,-1,0]],dtype=float)
    maxerr=0.;mismatch=0;checked=0
    for p,s in m._checked(l):
        a=p*m.page_size+s.start;b=p*m.page_size+s.stop;z=v[a:b];u=m.pages[p].state[s]
        ab=np.conj(z[:,0])*z[:,1]
        truth=np.stack((2*ab.real,2*ab.imag,abs(z[:,0])**2-abs(z[:,1])**2),axis=1)
        maxerr=max(maxerr,float(np.max(abs(truth-bloch[u]))))
        mismatch+=int(np.count_nonzero(flat[a:b]!=u));checked+=len(u)
    assert checked==n and mismatch==0 and maxerr<1e-12
    product=dict(qubits=n,gates_per_qubit=len(GATES)*3,gate_applications=n*len(GATES)*3,timing_seconds=times,median_seconds={k:float(np.median(v)) for k,v in times.items()},max_bloch_error=maxerr,flat_state_disagreements=mismatch,full_state_sweep=checked,dense_state_bytes=v.nbytes,flat_state_bytes=flat.nbytes,vqc_state_bytes=n,vqc_metadata_bytes=n*8)
    del v,flat;gc.collect()
    print("product",product,flush=True)
    product_meas,pm=timed(lambda:m.measure_product_z(l,np.random.default_rng(20270103)))
    hh=m.state_counts(l);assert product_meas==dict(zero=hh[0],one=hh[1],shots=n) and sum(hh[2:])==0
    product["measurement"]=dict(**product_meas,seconds=pm)
    _,reset=timed(lambda:m.reset_product(l))
    _,prep_time=timed(lambda:m.prepare_bell(l))
    _,x=timed(lambda:m.bell_pauli(l,"X"))
    _,z=timed(lambda:m.bell_pauli(l,"Z"))
    corr,ct=timed(lambda:m.bell_correlations(l))
    assert corr==dict(pairs=n//2,xx_plus=0,xx_minus=n//2,zz_plus=0,zz_minus=n//2,bell_counts=[0,0,0,n//2])
    # Isolated independent exact certificates for all four Bell states plus phase-sensitive case.
    exact=[]
    for xg,zg in ((False,False),(True,False),(False,True),(True,True)):
        gates=[["H",0],["CX",0,1]]+([["X",0]] if xg else [])+([["Z",0]] if zg else [])
        r=exact_job(2,gates);expected=[0.,.5,.5,0.] if xg else [.5,0.,0.,.5];assert np.allclose(r["basis_probabilities"],expected);exact.append(r)
        # Interference readout verifies relative phase, not just computational probabilities.
        r=exact_job(2,gates+[["CX",0,1],["H",0]]);assert np.argmax(r["basis_probabilities"])==int(zg)+2*int(xg);exact.append(r)
    with tempfile.TemporaryDirectory() as td:
        file=Path(td)/"10m.npz";digest,save=timed(lambda:m.checkpoint(file))
        restored,load=timed(lambda:VirtualMemory.restore(file,digest))
        assert restored.stats()==m.stats() and restored.bell_correlations(l)==corr
        assert all(np.array_equal(a.state,restored.pages[p].state) and np.array_equal(a.generation,restored.pages[p].generation) and np.array_equal(a.owner,restored.pages[p].owner) for p,a in m.pages.items())
        snap=dict(bytes=file.stat().st_size,sha256=digest,save_seconds=save,restore_seconds=load,all_slots_verified=True)
        del restored
    measured,mt=timed(lambda:m.measure_bell_z(l,np.random.default_rng(20270102)))
    # Independent readback of *every stored pair* after destructive measurement.
    h=np.zeros(4,dtype=np.int64)
    for p,s in m._checked(l):
        u=m.pages[p].state[s];h+=np.bincount(2*u[::2]+u[1::2],minlength=4)
    assert h.tolist()==measured["outcomes"] and h[0]==h[3]==0 and h.sum()==n//2
    print("bell",corr,measured,flush=True)
    _,release=timed(lambda:m.release(l,discard=True));assert m.active==0 and m.resident_bytes==0
    other=m.allocate(n-1,1,19)
    try:m.lookup_handle(l.handle(n-1),17);raise AssertionError("stale handle accepted")
    except ValueError:pass
    m.release(other,discard=True)
    # Sparse 1B namespace boundary only, not active 1B simulation.
    billion=VirtualMemory(1_000_000_000);far=billion.allocate(999_999_999,1,4)
    assert billion.lookup_handle(far.handle(0),4)==(999_999_999,0)
    out=dict(schema="vqc-v1-benchmark",environment=dict(python=platform.python_version(),numpy=np.__version__,platform=platform.platform(),cpu_count=os.cpu_count(),omp_threads=os.environ.get("OMP_NUM_THREADS"),openblas_threads=os.environ.get("OPENBLAS_NUM_THREADS"),physical_qpu=False,vmware=False),memory=dict(capacity=n,allocated=n,verified_unique_handles=handles,allocate_seconds=alloc,lookup_10000_seconds=look,release_seconds=release,resident_array_bytes=n*9,stale_rejected=True,after_release=m.stats(),billion_sparse_boundary=billion.stats()),product=product,bell=dict(**corr,reset_seconds=reset,prepare_seconds=prep_time,x_seconds=x,z_seconds=z,correlation_seconds=ct,measurement_seconds=mt,measurement=measured,independent_readback=h.tolist(),independent_pair_circuits=exact),checkpoint=snap,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
    Path(path).write_text(json.dumps(out,indent=2)+"\n")
    print("complete",path,"peak RSS",out["peak_rss_bytes"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--qubits",type=int,default=10_000_000);p.add_argument("--output",default=str(HERE/"evidence/10m-cpu.json"));a=p.parse_args();main(a.qubits,a.output)
