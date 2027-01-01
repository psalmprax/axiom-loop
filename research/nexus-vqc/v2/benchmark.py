"""Fair 10M runtime comparison, including full materialization and measurements."""
import ctypes as C,time,json,os,tempfile,resource,platform
from pathlib import Path
import numpy as np
from axiom_loop.vqc.adaptive import AdaptiveMemory
from axiom_loop.vqc.memory import PRODUCT,hash_file
from axiom_loop.vqc.native import NativeProduct
N=10_000_000;TRIALS=9
GATES=("H","S","H","X","SDG","Z","H","S","X","H","Z","SDG")
PREP=[(),("X",),("H",),("X","H"),("H","S"),("X","H","S")]
BOUNDS=np.linspace(0,N,7,dtype=int)
LABELS=np.arange(16,dtype=np.uint8)
P=np.ctypeslib.ndpointer(dtype=np.uint8,ndim=1,flags="C_CONTIGUOUS")
U64=np.ctypeslib.ndpointer(dtype=np.uint64,ndim=1,flags="C_CONTIGUOUS")
lib=C.CDLL(os.environ["VQC_REFERENCE"])
lib.flat_map.argtypes=[P,C.c_size_t,P];lib.flat_map.restype=C.c_int
lib.flat_copy_map.argtypes=[P,P,C.c_size_t,P];lib.flat_copy_map.restype=C.c_int
lib.flat_measure.argtypes=[P,P,C.c_size_t,C.POINTER(C.c_uint64)];lib.flat_measure.restype=C.c_int
lib.flat_bell_measure.argtypes=[P,P,C.c_size_t,U64];lib.flat_bell_measure.restype=C.c_int
strong=NativeProduct(os.environ["VQC_NATIVE"])
def mapping(gates):
    z=np.arange(6,dtype=np.uint8)
    for g in gates:z=PRODUCT[g][z]
    return z
def timeit(f):
    t=time.perf_counter();r=f();return r,time.perf_counter()-t
def cohort():
    m=AdaptiveMemory(N);l=m.allocate(0,N,1);a=np.empty(N,dtype=np.uint8)
    for i,gs in enumerate(PREP):
        x,y=map(int,BOUNDS[i:i+2]);a[x:y]=i
        if gs:m.apply_sequence(l,list(gs),x,y-x)
    assert np.array_equal(m.materialize(l),a)
    return m,l,a
def hist(a):return strong.count_labels(a)
def interval_compile(ops,native=False):
    # Independent classical coordinate compression, no runtime, lease, or run objects.
    boundaries=np.unique(np.array([*BOUNDS,*[p for a,b,_ in ops for p in (a,b)]],dtype=np.int64))
    labels=np.searchsorted(BOUNDS[1:],boundaries[:-1],side="right").astype(np.uint8)
    for a,b,g in ops:
        x,y=np.searchsorted(boundaries,[a,b]);labels[x:y]=mapping(g)[labels[x:y]]
    out=strong.expand_runs(boundaries[1:].astype("<u8"),labels,0,N) if native else np.empty(N,dtype=np.uint8);h=[0]*11
    for a,b,c in zip(boundaries,boundaries[1:],labels):
        if not native:out[a:b].fill(c)
        h[int(c)]+=int(b-a)
    return out,h
def timed_cases(name,setup,arms):
    times={k:[] for k in arms};peak={k:[] for k in arms};outputs=0;wins={}
    for i in range(TRIALS):
        ctx=setup()
        ks=list(arms);ks=ks[i%len(ks):]+ks[:i%len(ks)];out={}
        for k in ks:
            res,t=timeit(lambda:arms[k](ctx));times[k].append(t);out[k]=res[:2];peak[k].append(res[2] if len(res)>2 else 0)
        ref=out["flat_native"]
        for k,(v,h) in out.items():
            assert v.shape==(N,) and v.dtype==np.uint8 and np.array_equal(ref[0],v) and ref[1]==h,(name,k)
            outputs+=len(v)
        del out,ctx
    med={k:float(np.median(v)) for k,v in times.items()}
    for k in times:
        if k!="adaptive":wins[k]=sum(a<b for a,b in zip(times["adaptive"],times[k]))
    row=dict(name=name,trials=TRIALS,seconds=times,median_seconds=med,adaptive_speedup={k:med[k]/med["adaptive"] for k in med if k!="adaptive"},adaptive_wins=wins,all_output_bytes_verified=outputs,all_counts_equal=True,adaptive_accounted_resident_bytes=peak["adaptive"])
    print(name,row["median_seconds"],row["adaptive_speedup"],flush=True);return row
def global_setup():return cohort()
def global_adaptive(ctx):
    m,l,_=ctx;m.apply_sequence(l,list(GATES));return m.materialize(l),m.state_counts(l),m.resident_bytes
def global_flat(ctx):
    _,_,a=ctx;mp=mapping(GATES);out=np.empty_like(a)
    assert lib.flat_copy_map(a,out,N,mp)
    # Exact cached input cohort histogram, transformed not rescanned.
    h=[0]*11
    for i,n in enumerate(np.diff(BOUNDS)):h[int(mp[i])]+=int(n)
    return out,h,a.nbytes
def global_classical(ctx):return (*interval_compile([(0,N,GATES)]),0)
def global_classical_native(ctx):return (*interval_compile([(0,N,GATES)],native=True),0)
def range_cases(seed):
    rng=np.random.default_rng(seed);ops=[]
    for i in range(64):
        a,b=sorted(map(int,rng.integers(0,N+1,2)))
        if a==b:b=min(N,a+1);a=min(a,b-1)
        g=tuple(str(x) for x in rng.choice(tuple(PRODUCT),size=3));ops.append((a,b,g))
    def adapt(ctx):
        m,l,_=ctx
        m.apply_program(l,ops)
        return m.materialize(l),m.state_counts(l),m.resident_bytes
    def flat(ctx):
        _,_,a=ctx;out=a.copy()
        for x,y,g in ops:assert lib.flat_map(out[x:y],y-x,mapping(g))
        return out,hist(out),a.nbytes
    def classical(ctx):return (*interval_compile(ops),0)
    def classical_native(ctx):return (*interval_compile(ops,native=True),0)
    return timed_cases("range-"+str(seed),cohort,dict(adaptive=adapt,flat_native=flat,classical_interval=classical,classical_interval_native=classical_native))
def product_measure(tape):
    def adapt(ctx):
        m,l,_=ctx;h=m.measure_product_tape(l,tape)
        return m.materialize(l),[h["zero"],h["one"]]+[0]*9,m.resident_bytes
    def flat(ctx):
        _,_,v=ctx;one=C.c_uint64();assert lib.flat_measure(v,tape,N,C.byref(one))
        return v.copy(),[N-one.value,one.value]+[0]*9,v.nbytes
    return timed_cases("product-measure+tape+readout",cohort,dict(adaptive=adapt,flat_native=flat))
def bell_measure(tape):
    def setup():
        m=AdaptiveMemory(N);l=m.allocate(0,N,1);m.prepare_bell(l);m.bell_pauli(l,"X");m.bell_pauli(l,"Z")
        v=np.empty(N,dtype=np.uint8);v[::2]=9;v[1::2]=10;return m,l,v
    def adapt(ctx):
        m,l,_=ctx;h=m.measure_bell_tape(l,tape)
        return m.materialize(l),h["outcomes"],m.resident_bytes
    def flat(ctx):
        _,_,v=ctx;h=np.zeros(4,dtype=np.uint64);assert lib.flat_bell_measure(v,tape,N//2,h)
        return v.copy(),h.tolist(),v.nbytes
    return timed_cases("bell-measure+tape+readout",setup,dict(adaptive=adapt,flat_native=flat))
def entropy(tape):
    def setup():
        m=AdaptiveMemory(N);l=m.allocate(0,N,1);m.apply(l,"H");m.measure_product_tape(l,tape)
        return m,l,tape.copy(),np.packbits(tape,bitorder="little"),int(np.count_nonzero(tape))
    def adapt(ctx):
        m,l,*_=ctx;m.apply_sequence(l,list(GATES))
        return m.materialize(l),m.state_counts(l),m.resident_bytes
    def flat(ctx):
        _,_,v,_,ones=ctx;out=np.empty_like(v);mp=mapping(GATES);assert lib.flat_copy_map(v,out,N,mp)
        h=[0]*11;h[int(mp[0])]=N-ones;h[int(mp[1])]=ones
        return out,h,v.nbytes
    def packed(ctx):
        _,_,_,bits,ones=ctx;mp=mapping(GATES);c0,c1=map(int,mp[:2])
        out=strong.unpack_binary(bits,0,N,c0,c1);h=[0]*11;h[c0]=N-ones;h[c1]=ones
        return out,h,bits.nbytes
    return timed_cases("packed-measured-fallback+readout",setup,dict(adaptive=adapt,flat_native=flat,classical_packed=packed))
def checkpoints():
    rows={k:[] for k in ("adaptive","flat_raw","flat_zip")};m,l,a=cohort()
    with tempfile.TemporaryDirectory() as td:
        for i in range(5):
            keys=list(rows);keys=keys[i%3:]+keys[:i%3]
            for k in keys:
                path=Path(td)/("state-"+k+".npz")
                def flat_save():
                    fd,tmp=tempfile.mkstemp(dir=td)
                    try:
                        with os.fdopen(fd,"wb") as f:
                            (np.savez if k=="flat_raw" else np.savez_compressed)(f,state=a,meta=np.array([l.owner,l.start,l.count,l.epoch],dtype=np.int64));f.flush();os.fsync(f.fileno())
                        sha=hash_file(tmp);os.replace(tmp,path);fd2=os.open(td,os.O_RDONLY)
                        try:os.fsync(fd2)
                        finally:os.close(fd2)
                        return sha
                    finally:
                        if os.path.exists(tmp):os.unlink(tmp)
                def flat_load(digest):
                    assert hash_file(path)==digest
                    with np.load(path,allow_pickle=False) as d:
                        assert d["meta"].tolist()==[l.owner,l.start,l.count,l.epoch]
                        v=d["state"];assert v.dtype==np.uint8 and v.shape==(N,) and not np.any(v>=6);return v
                digest,save=timeit(lambda:m.checkpoint(path) if k=="adaptive" else flat_save())
                # Restore AND full copy/validation included for all, adaptive may stay compressed.
                if k=="adaptive":
                    v,restore=timeit(lambda:AdaptiveMemory.restore(path,digest).materialize(l))
                else:v,restore=timeit(lambda:flat_load(digest))
                assert np.array_equal(v,a)
                rows[k].append(dict(bytes=path.stat().st_size,save_seconds=save,restore_readout_seconds=restore))
    return dict(trials=rows,median={k:{field:float(np.median([r[field] for r in v])) for field in ("bytes","save_seconds","restore_readout_seconds")} for k,v in rows.items()},full_output_equal=True)
def main():
    rng=np.random.default_rng(20270131)
    t,t_sec=timeit(lambda:rng.integers(0,2,N,dtype=np.uint8));bt,b_sec=timeit(lambda:rng.integers(0,2,N//2,dtype=np.uint8))
    global_row=timed_cases("global-fused+readout",global_setup,dict(adaptive=global_adaptive,flat_native=global_flat,classical_interval=global_classical,classical_interval_native=global_classical_native))
    rows=[global_row,range_cases(543211),range_cases(998631),product_measure(t),bell_measure(bt),entropy(t)]
    cp=checkpoints();print("checkpoint",cp["median"],flush=True)
    out=dict(schema="vqc-v2-efficiency",qubits=N,trial_count=TRIALS,seed=20270131,tape_generation_seconds=dict(product=t_sec,bell=b_sec),tape_bytes=N+N//2,native_runtime=bool(AdaptiveMemory().native),cpu_thread_env=dict(OMP=os.environ.get("OMP_NUM_THREADS"),OPENBLAS=os.environ.get("OPENBLAS_NUM_THREADS")),environment=dict(python=platform.python_version(),numpy=np.__version__,platform=platform.platform(),cpus=os.cpu_count()),panels=rows,checkpoints=cp,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
    (Path(__file__).parent/"evidence/efficiency-final.json").write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":main()
