"""Proof-preserving full-hyperedge fallback for the frozen remote-CX winner.

Known single-fault syndromes use the independently certified lookup in both
arms. The new fallback uses the actual full DEM and BP-OSD. No extrapolation
of a finite sampled advantage to a certified multi-fault upper bound.
"""
import json
import time
from fractions import Fraction
import numpy as np
import stim
import pymatching
from logical import circuit,noisy,single_faults,require
from scipy.stats import beta
from scipy.sparse import csr_matrix
from industry import independent_arrays,digest

SHOTS=32768
DEVELOPMENT=11937211
CONFIRMATION=17310341


def interval(k,n):
    return [float(beta.ppf(.025,k,n-k+1)) if k else 0,
            float(beta.ppf(.975,k+1,n-k)) if k<n else 1]


def verify_candidate(c,ds,obs,table,old,new,prob):
    require(old.shape==new.shape==obs.shape,"output mismatch")
    for j,row in enumerate(np.packbits(ds,axis=1,bitorder="little")):
        v=table.get(row.tobytes())
        if v is not None:
            v=np.array([(v>>k)&1 for k in range(c.num_observables)],np.uint8)
            require(np.array_equal(old[j],v) and np.array_equal(new[j],v),"single fault override")
    return dict(old_fails=int(np.any(old!=obs,axis=1).sum()),
                new_fails=int(np.any(new!=obs,axis=1).sum()),
                sample_sha256=digest(ds,obs),old_sha256=digest(old),new_sha256=digest(new))


def compare_one(basis,seed,shots):
    import ldpc
    c,_=noisy(circuit("2020",basis,True))
    start=time.process_time_ns()
    table,alternatives=single_faults(c)
    census_ns=time.process_time_ns()-start
    ds,obs=c.compile_detector_sampler(seed=seed).sample(shots,separate_observables=True)
    packed=np.packbits(ds,axis=1,bitorder="little")
    packed_bytes=[row.tobytes() for row in packed]
    requested=np.array([i for i,key in enumerate(packed_bytes) if key not in table],dtype=int)
    start=time.process_time_ns()
    dem=c.detector_error_model(decompose_errors=True,ignore_decomposition_failures=True)
    graph=stim.DetectorErrorModel()
    dropped=0
    for op in dem.flattened():
        if op.type=="error":
            sizes=[0]
            for t in op.targets_copy():
                if t.is_separator():
                    sizes.append(0)
                elif t.is_relative_detector_id():
                    sizes[-1]+=1
            if any(s not in (1,2) for s in sizes):
                dropped+=1
                continue
        graph.append(op)
    matcher=pymatching.Matching.from_detector_error_model(graph,enable_correlations=True)
    old_init=time.process_time_ns()-start
    start=time.process_time_ns()
    standard=matcher.decode_batch(packed,bit_packed_shots=True,
                                  bit_packed_predictions=True,enable_correlations=True)
    for i,key in enumerate(packed_bytes):
        standard[i,0]=table.get(key,standard[i,0])
    old=np.unpackbits(standard,axis=1,bitorder="little")[:,:3]
    old_ns=time.process_time_ns()-start
    start=time.process_time_ns()
    h,o,p=independent_arrays(c.detector_error_model(decompose_errors=False))
    hs,os=csr_matrix(h),csr_matrix(o)
    bp=ldpc.BpOsdDecoder(hs,channel_probs=p,max_iterations=20)
    new_init=time.process_time_ns()-start
    start=time.process_time_ns()
    output=np.zeros((shots,3),dtype=np.uint8)
    for i,key in enumerate(packed_bytes):
        if key in table:
            output[i]=[(table[key]>>j)&1 for j in range(3)]
    invalid=0
    cache={}
    for i in requested:
        key=packed_bytes[i]
        if key in cache:
            output[i]=cache[key]
            continue
        error=bp.decode(ds[i].astype(np.uint8))
        if not np.array_equal(hs@error%2,ds[i]):
            invalid+=1
            output[i]=old[i]
        else:
            output[i]=os@error%2
            cache[key]=output[i].copy()
    new_ns=time.process_time_ns()-start
    summary=verify_candidate(c,ds,obs,table,old,output,p)
    return dict(basis=basis,seed=seed,shots=shots,independent_fault_alternatives=alternatives,
                fallback_calls=len(requested),unique_fallback_solved=len(cache),fallback_invalid=invalid,omitted_old_terms=dropped,
                full_dem_columns=h.shape[1],shared_census_cpu_ns=census_ns,
                old_total_cpu_ns=census_ns+old_init+old_ns,new_total_cpu_ns=census_ns+new_init+new_ns,
                old_interval95=interval(summary["old_fails"],shots),
                new_interval95=interval(summary["new_fails"],shots),**summary)


def run(shots=SHOTS):
    rows=[dict(panel=name,**compare_one(b,seed+i,shots))
          for name,seed in [("development",DEVELOPMENT),("confirmation",CONFIRMATION)]
          for i,b in enumerate("xz")]
    acceptable=all(r["fallback_invalid"]==0 and r["new_fails"]<=r["old_fails"] for r in rows)
    # Accuracy and latency are recorded separately. Never silently trade them.
    pareto=acceptable and all(r["new_total_cpu_ns"]<=r["old_total_cpu_ns"] for r in rows)
    return dict(rows=rows,accuracy_candidate=acceptable,pareto_admitted=pareto,
                scope="matched DEM samples and exact independent single-fault lookup, CPU only")


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
