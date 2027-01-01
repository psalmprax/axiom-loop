"""Full 10M-slot repeated preparations; same-tape exact and independent Stim references."""
import argparse, ctypes, hashlib, json, os, platform, statistics, time
from functools import reduce
from pathlib import Path
import numpy as np
import stim
from axiom_loop.vqc.factorized import TemplateBank,_state,calibrate
N=40
COPIES=250_000
SEED=20270101
REPEATS=11

def workloads():
    yield 'ghz40', [('H',0)]+[('CX',0,i) for i in range(1,N)], 'Z'*N
    graph=[('H',i) for i in range(N)]+[('CZ',i,i+1) for i in range(N-1)]
    yield 'graph40_z',graph,'Z'*N
    yield 'graph40_x',graph,'X'*N
    for rank in (8,24):
        gates=[('H',i) for i in range(rank)]+[('CX',i,j) for i in range(rank) for j in range(rank,N) if (i*13+j*7)%11<4]
        yield f'rank{rank}_entangled',gates,'Z'*N
    gates=[]
    for q in range(0,N,5):
        gates += [('H',q)]+[('CX',q,i) for i in range(q+1,q+5)]
    yield 'eight_ghz5',gates,'Z'*N

def circuit(gates,basis):
    c=stim.Circuit()
    for name,*qs in gates:c.append({'SDG':'S_DAG'}.get(name,name),qs)
    for i,b in enumerate(basis):
        if b=='Y':c.append('S_DAG',[i])
        if b in 'XY':c.append('H',[i])
    return c

def timed(f):
    f(); samples=[]
    for _ in range(REPEATS):
        start=time.perf_counter_ns(); a=f(); samples.append(time.perf_counter_ns()-start)
    return statistics.median(samples)/1e6,a

def ref(lib,name,plan,tape):
    g=np.asarray(plan.support.generators,dtype=np.uint64)
    out=np.empty_like(tape)
    getattr(lib,name)(tape,len(tape),g,len(g),plan.support.base,out)
    return out

def prepared_reference(lib,plan):
    r=plan.rank; g=plan.support.generators
    kind=1 if g==tuple(1<<i for i in range(r)) else 2 if r<=12 else 3
    if kind==1 or r<=1: table=np.empty(0,dtype=np.uint64)
    else:
        def make(cols,limit):
            return [reduce(int.__xor__,(v for j,v in enumerate(cols) if x>>j&1),0) for x in range(limit)]
        table=np.asarray(make(g,1<<r) if kind==2 else [v for i in range(0,r,8) for v in make(g[i:i+8],256)],dtype=np.uint64)
    def run(rng):
        if r==0:return np.full(COPIES,plan.support.base,dtype=np.uint64)
        if r==1: raw=rng.integers(0,256,size=(COPIES+7)//8,dtype=np.uint8)
        elif r<=32:
            bits=8 if r<=8 else 16 if r<=16 else 32
            raw=rng.integers(0,1<<bits,size=COPIES,dtype=np.dtype("uint"+str(bits)))
        else:raw=rng.bit_generator.random_raw(COPIES)
        out=np.empty(COPIES,dtype=np.uint64)
        lib.affine_prepared(raw.ctypes.data,COPIES,r,plan.support.base,g[0],kind,table,out)
        return out
    return run

def stim_words(sampler):
    a=sampler.sample(shots=COPIES,bit_packed=True)
    b=np.zeros((len(a),8),dtype=np.uint8)
    b[:,:a.shape[1]]=a
    return b.view('<u8').reshape(-1)

def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()

def parity(x):
    x=x.copy()
    for k in (32,16,8,4,2,1):x^=x>>np.uint64(k)
    return x&1

def oracle_checks(plan,template,gates,basis,outputs):
    sim=stim.TableauSimulator(); sim.do(circuit(gates,'Z'*N))
    for x,z,p in template.rows:
        pauli=''.join('Y' if x>>i&1 and z>>i&1 else 'X' if x>>i&1 else 'Z' if z>>i&1 else 'I' for i in range(N))
        phase=(p-pauli.count('Y'))%4
        assert phase in (0,2)
        assert sim.peek_observable_expectation(stim.PauliString(pauli))==(1 if phase==0 else -1)
    measured=stim.TableauSimulator(); measured.do(circuit(gates,basis))
    # Independent Gaussian elimination on affine generators; verify every
    # nullspace constraint with Stim and against every materialized sample.
    rows=list(plan.support.generators); pivots=[]; r=0
    for j in range(N):
        k=next((k for k in range(r,len(rows)) if rows[k]>>j&1),None)
        if k is None:continue
        rows[r],rows[k]=rows[k],rows[r]
        for k in range(len(rows)):
            if k!=r and rows[k]>>j&1:rows[k]^=rows[r]
        pivots.append(j);r+=1
    null=[(1<<j)|sum(1<<p for p,mask in zip(pivots,rows) if mask>>j&1)
          for j in range(N) if j not in pivots]
    for mask in null:
        expected=(mask&plan.support.base).bit_count()%2
        p=''.join('Z' if mask>>i&1 else 'I' for i in range(N))
        assert measured.peek_observable_expectation(stim.PauliString(p))==1-2*expected
        for a in outputs:assert np.all(parity(a&np.uint64(mask))==expected)
    max_dev=0.
    for i in range(N):
        p='I'*i+'Z'+'I'*(N-i-1)
        expected=(1-measured.peek_observable_expectation(stim.PauliString(p)))/2
        for a in outputs:
            dev=abs(float(np.mean((a>>np.uint64(i))&1))-expected)
            max_dev=max(max_dev,dev)
            assert dev<.01
    return len(null),max_dev

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--reference',required=True)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    lib=ctypes.CDLL(args.reference)
    arr=np.ctypeslib.ndpointer(dtype=np.uint64,ndim=1,flags='C_CONTIGUOUS')
    for name in ('affine_direct','affine_chunk'):
        f=getattr(lib,name)
        f.argtypes=[arr,ctypes.c_size_t,arr,ctypes.c_uint,ctypes.c_uint64,arr]
        f.restype=None
    lib.affine_prepared.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint,
        ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint,arr,arr]
    lib.affine_prepared.restype=None
    tape=np.random.default_rng(SEED).bit_generator.random_raw(COPIES)
    results=[]
    for name,gates,basis in workloads():
        _state.cache_clear(); t=time.perf_counter_ns()
        bank=TemplateBank(); bank.add(N,gates,COPIES,basis)
        compile_ms=(time.perf_counter_ns()-t)/1e6
        template,plan,copies=bank.jobs[0]
        c=circuit(gates,basis); c.append('M',list(range(N)))
        t=time.perf_counter_ns(); sampler=c.compile_sampler(seed=SEED)
        stim_compile_ms=(time.perf_counter_ns()-t)/1e6
        methods={'adaptive_native':lambda:plan.sample(tape),
                 'adaptive_numpy':lambda:plan.sample(tape,native=False),
                 'direct_c':lambda:ref(lib,'affine_direct',plan,tape),
                 'chunk_c':lambda:ref(lib,'affine_chunk',plan,tape)}
        measured={k:timed(f) for k,f in methods.items()}
        reference=measured['direct_c'][1]
        assert all(np.array_equal(a,reference) for _,a in measured.values())
        stim_ms,stim_a=timed(lambda:stim_words(sampler))
        assert not np.any(reference>>N) and not np.any(stim_a>>N)
        constraints,dev=oracle_checks(plan,template,gates,basis,[reference,stim_a])
        streams={k:np.random.default_rng(SEED) for k in methods}
        def full(k):
            words=streams[k].bit_generator.random_raw(COPIES)
            if k=='adaptive_native':return plan.sample(words)
            if k=='adaptive_numpy':return plan.sample(words,native=False)
            return ref(lib,'affine_direct' if k=='direct_c' else 'affine_chunk',plan,words)
        t=time.perf_counter_ns()
        prepared=prepared_reference(lib,plan)
        prepared_compile_ms=(time.perf_counter_ns()-t)/1e6
        rng_a=np.random.default_rng(SEED);rng_b=np.random.default_rng(SEED)
        rng_c=np.random.default_rng(SEED)
        compact_a=plan.sample_random(COPIES,rng_a)
        compact_b=prepared(rng_b)
        assert np.array_equal(compact_a,compact_b)
        assert np.array_equal(compact_a,plan.sample_random(COPIES,rng_c,native=False))
        constraints2,dev2=oracle_checks(plan,template,gates,basis,[compact_a])
        assert constraints2==constraints
        dev=max(dev,dev2)
        selected=calibrate(plan,COPIES,seed=SEED-1)
        holdout=np.random.default_rng(SEED+1)
        holdout_sample=selected.sample(COPIES,holdout)
        _,holdout_dev=oracle_checks(plan,template,gates,basis,[holdout_sample])
        dev=max(dev,holdout_dev)
        arms={k:(lambda k=k:full(k)) for k in methods}
        arms.update(compact_native=lambda:plan.sample_random(COPIES,rng_a),
                    compact_reference=lambda:prepared(rng_b),stim=lambda:stim_words(sampler),
                    calibrated=lambda:selected.sample(COPIES,holdout))
        times={k:[] for k in arms}
        order=list(arms)
        for f in arms.values():f()
        for iteration in range(REPEATS):
            for k in order[iteration%len(order):]+order[:iteration%len(order)]:
                t=time.perf_counter_ns(); sample=arms[k]();times[k].append(time.perf_counter_ns()-t)
        e2e={k:statistics.median(v)/1e6 for k,v in times.items()}
        ms={k:v[0] for k,v in measured.items()}
        best=min(e2e['direct_c'],e2e['chunk_c'],e2e['stim'],e2e['compact_reference'])
        row=dict(workload=name,slots=bank.active,width=N,copies=copies,rank=plan.rank,
                 component_sizes=[len(qs) for qs,_ in template.components],mode=plan.mode,
                 preparation_gates_per_copy=len(gates),compile_ms=compile_ms,
                 stim_compile_ms=stim_compile_ms,tape_only_ms=ms,rng_inclusive_ms=e2e,
                 speedup_vs_best_classical=best/e2e['compact_native'],
                 compact_prepared_reference_compile_ms=prepared_compile_ms,
                 calibration_method=selected.method,calibration_ms=selected.calibration_ns/1e6,
                 calibration_training_ms={k:v/1e6 for k,v in selected.median_ns},
                 calibrated_speedup_vs_best_classical=best/e2e['calibrated'],
                 compact_same_tape_sha256=digest(compact_a),
                 compact_rng_bytes=(COPIES+7)//8 if plan.rank==1 else COPIES*(1 if plan.rank<=8 else 2 if plan.rank<=16 else 4 if plan.rank<=32 else 8),
                 materialized_output_bytes=reference.nbytes,
                 canonical_generator_payload_bytes=N*17,affine_payload_bytes=(plan.rank+1)*8,
                 lookup_bytes=int(plan._native_tables.nbytes),same_tape_sha256=digest(reference),
                 stim_sha256=digest(stim_a),verified_stabilizer_generators=N,
                 verified_constraints=constraints,max_marginal_absolute_deviation=dev)
        results.append(row)
        print(name,plan.mode,f"{row['speedup_vs_best_classical']:.3f}x",e2e,flush=True)
    out=dict(schema='nexus-vqc-v3-benchmark-1',scope='independent repeated Clifford preparations, terminal measurement; not arbitrary entanglement or quantum advantage',
             seed=SEED,repeats=REPEATS,python=platform.python_version(),platform=platform.platform(),
             numpy=np.__version__,stim=stim.__version__,native_enabled=bool(os.environ.get('VQC_FACTOR_NATIVE')),
             workloads=results)
    Path(args.output).write_text(json.dumps(out,indent=2)+'\n')

if __name__=='__main__':main()
