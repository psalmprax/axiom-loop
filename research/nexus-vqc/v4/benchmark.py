"""Hybrid exact vs existing scalar exact frame and optimized vectorized CPU.
1B-slot stream is executed, not extrapolated. No giant simultaneous allocation.
"""
import hashlib,json,time,statistics,platform
from pathlib import Path
import numpy as np
from axiom_loop.vqc.hybrid import compile_hybrid,exact_expectation
from axiom_gtc.exact_frame_simulator import FactoredFrameSimulator
from axiom_gtc.qwp_quantum_processor import execute,compile_gates
HERE=Path(__file__).parent;SEED=20270101
def timed(f,repeats=9):
    a=f();ts=[]
    for _ in range(repeats):
        t=time.perf_counter_ns();a=f();ts.append(time.perf_counter_ns()-t)
    return statistics.median(ts)/1e6,a

def ghz(n):return [('H',0),('T',0),('H',0)]+[('CX',0,i) for i in range(1,n)]
def workloads():
    yield 'biased_ghz40',40,ghz(40),'Z'*40
    yield 'magic_graph40',40,[('H',i) for i in range(40)]+[('T',i) for i in range(0,40,4)]+[('CZ',i,i+1) for i in range(39)],'Z'*40
    gates=[]
    for q in range(0,40,5):
        gates += [(g[0],*(i+q for i in g[1:])) for g in ghz(5)]
    yield 'eight_magic_ghz5',40,gates,'Z'*40
    gates=ghz(32)+[('H',i) for i in range(32,40)]
    yield 'hybrid_magic_clifford',40,gates,'Z'*40
    block=[('CZ',2,1),('S',0),('H',0),('S',3),('TDG',3),('TDG',2),('CZ',2,3),('TDG',3),
           ('S',3),('CX',0,1),('TDG',0),('CX',3,2),('H',3),('H',2),('H',1),('T',1)]
    gates=[(op,*(q+i for i in qs)) for q in range(0,40,4) for op,*qs in block]
    for q in range(0,36,4):gates.extend([('CX',q,q+4),('CX',q,q+4)])
    yield 'fused_magic40',40,gates,'Z'*40
    block=[('CX',2,0),('T',2),('TDG',1),('CZ',1,0),('TDG',1),('H',0),('H',0),('H',3),('S',2),
           ('CX',1,0),('S',3),('S',3),('CX',0,2),('TDG',1),('TDG',2),('TDG',0),('CZ',3,1),('T',3),('S',0),
           ('T',2),('H',3),('T',0),('TDG',3),('CZ',1,2),('CX',3,2),('H',2),('T',1),('CZ',2,0),('S',3),('H',1)]
    gates=[(op,*(q+i for i in qs)) for q in range(0,40,4) for op,*qs in block]
    for q in range(0,36,4):gates.extend([('CX',q,q+4),('CX',q,q+4)])
    yield 'fused_biased40',40,gates,'Z'*40

def stream_trial(name,n,gates,basis,copies):
    t=time.perf_counter();p=compile_hybrid(n,gates,basis);compile_sec=time.perf_counter()-t
    hist=np.zeros((10,16),dtype=np.int64) if name in ('fused_magic40','fused_biased40') else None
    h=hashlib.sha256();ones=0;bad=0;total=0;max_bytes=0;t=time.perf_counter()
    for words in p.stream(copies,np.random.default_rng(SEED),batch=250000):
        h.update(words.tobytes());total+=len(words);max_bytes=max(max_bytes,words.nbytes)
        assert not np.any(words>>np.uint64(n)) if n<64 else True
        if name=='biased_ghz40':
            bad+=int(np.count_nonzero((words!=0)&(words!=(1<<n)-1)));ones+=int(np.count_nonzero(words))
        elif name=='eight_magic_ghz5':
            for q in range(0,n,5):
                part=(words>>np.uint64(q))&31;bad+=int(np.count_nonzero((part!=0)&(part!=31)))
        elif name in ('fused_magic40','fused_biased40'):
            for i in range(10):hist[i]+=np.bincount(((words>>np.uint64(i*4))&15).astype(np.int64),minlength=16)
        elif name=='hybrid_magic_clifford':
            part=words&np.uint64((1<<32)-1);bad+=int(np.count_nonzero((part!=0)&(part!=(1<<32)-1)))
    sec=time.perf_counter()-t
    assert total==copies and bad==0
    if name=='biased_ghz40':assert abs(ones/copies-(1-2**-.5)/2)<.004
    max_block_deviation=None
    if hist is not None:
        from qiskit import QuantumCircuit
        from qiskit.quantum_info import Statevector
        circuit=QuantumCircuit(4)
        for op,*qs in gates[:16 if name=='fused_magic40' else 30]:getattr(circuit,op.lower())(*qs)
        expected=Statevector.from_instruction(circuit).probabilities()
        assert np.all(hist[:,expected<1e-14]==0)
        max_block_deviation=float(np.max(abs(hist/copies-expected)))
        assert max_block_deviation<.01
    return dict(name=name,width=n,copies=copies,logical_slots=n*copies,compile_seconds=compile_sec,
        streaming_seconds=sec,output_sha256=h.hexdigest(),materialized_output_bytes=8*copies,
        max_materialized_batch_bytes=max_bytes,correlation_errors=bad,ones=ones,
        uniform_rank=p.uniform.rank,biased_factors=len(p.biased),component_sizes=p.component_sizes,modes=p.modes,
        frame_metrics=p.frame_metrics,max_block_marginal_deviation=max_block_deviation)

def kernel_trial():
    n=40;p=compile_hybrid(n,ghz(n));f=p.biased[0];tape=np.random.default_rng(SEED).bit_generator.random_raw(250000)
    arms=dict(native=lambda:f.decode_tape(tape,np.random.default_rng(80)),
              numpy_search=lambda:f.decode_tape(tape,np.random.default_rng(80),native=False),
              numpy_compare=lambda:f.decode_tape(tape,np.random.default_rng(80),native=False,method='compare'))
    from axiom_loop.vqc.hybrid import _thresholds
    def where_reference():
        _,_,cuts,aligned=_thresholds(f.weights)
        cut=np.uint64(cuts[0]);out=np.where(tape>=cut,np.uint64(f.words[1]),np.uint64(f.words[0]))
        if not aligned[0]:
            ids=np.flatnonzero(tape==cut)
            if len(ids):out[ids]=f.decode_tape(tape[ids],np.random.default_rng(80),native=False)
        return out
    arms['numpy_where']=where_reference
    reference=arms['numpy_compare']();times={}
    for k,fn in arms.items():
        ms,out=timed(fn);assert np.array_equal(out,reference);times[k]=ms
    # Compare complete 1024-shot sampling against the existing exact frame implementation.
    frame=FactoredFrameSimulator(n,max_support=4096).run(ghz(n))
    t=time.perf_counter();old=np.asarray(frame.sample_z(1024,seed=SEED),dtype=np.uint64);old_ms=(time.perf_counter()-t)*1000
    new_ms,new=timed(lambda:p.sample(1024,np.random.default_rng(SEED)))
    assert np.all((new==0)|(new==(1<<n)-1)) and np.all((old==0)|(old==(1<<n)-1))
    # Strong exact same-tape comparison; scalar frame uses independent RNG.
    return dict(tape_words=len(tape),classify_ms=times,native_vs_best_numpy=min(times['numpy_search'],times['numpy_compare'],times['numpy_where'])/times['native'],
        same_tape_sha256=hashlib.sha256(reference.tobytes()).hexdigest(),
        frame_shots=1024,existing_frame_ms=old_ms,hybrid_ms=new_ms,frame_speedup=old_ms/new_ms,
        old_ones=int(np.count_nonzero(old)),new_ones=int(np.count_nonzero(new)))

def tensor_trial():
    # Separate numerical tensor contraction and exact frame, comparing
    # observables on the same connected 40-qubit Clifford+T template.
    n=40;g=ghz(n)
    t=time.perf_counter();m=execute(compile_gates(n,g),backend='mps',max_bond=8);sec=time.perf_counter()-t
    z=np.diag([1,-1]).astype(complex);x=np.array([[0,1],[1,0]],complex)
    obs=[('Z'+'I'*(n-1),{0:z}),('Z'+'I'*(n-2)+'Z',{0:z,n-1:z}),('X'*n,{i:x for i in range(n)})]
    rows=[]
    for word,ops in obs:
        actual=m.expectation_product(ops);exact=complex(exact_expectation(n,g,word))
        assert abs(actual-exact)<1e-10
        rows.append(dict(pauli=word,exact=float(exact.real),mps=float(actual.real),abs_error=abs(actual-exact)))
    return dict(width=n,bond=m.max_actual_bond,stored_amplitudes=m.stored_amplitudes,discarded_norm_sum=m.discarded_norm_sum,
        norm=m.norm_squared(),seconds=sec,observables=rows,scope='numerical MPS cross-check, not an exact floating-point proof')

def main():
    rows=[]
    for name,n,g,b in workloads():
        row=stream_trial(name,n,g,b,250000);rows.append(row);print(name,row['streaming_seconds'],row['modes'],flush=True)
    name,n,g,b=next(workloads());large=stream_trial(name,n,g,b,25_000_000)
    print('1B',large['streaming_seconds'],large['materialized_output_bytes'],flush=True)
    out=dict(schema='vqc-hybrid-v4-benchmark/v1',seed=SEED,platform=platform.platform(),ten_million=rows,
             billion=large,kernel=kernel_trial(),tensor=tensor_trial())
    (HERE/'evidence'/'benchmark.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out['kernel'],out['tensor'],flush=True)
if __name__=='__main__':main()
