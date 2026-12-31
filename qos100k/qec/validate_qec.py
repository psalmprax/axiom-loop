"""Circuit-level empirical QEC and separate exact perfect-recovery CSS composition."""
import argparse, hashlib, itertools, json, math, os, time
from pathlib import Path
from fractions import Fraction
from collections import Counter
import numpy as np
from scipy.stats import beta

def upper(k,n,alpha):
    return float(beta.ppf(1-alpha,k+1,n-k)) if k<n else 1.

def surface(basis,d,p,shots,seed):
    import stim, pymatching
    c=stim.Circuit.generated("surface_code:rotated_memory_"+basis,distance=d,rounds=d,
        after_clifford_depolarization=p,before_round_data_depolarization=p,
        before_measure_flip_probability=p,after_reset_flip_probability=p)
    dem=c.detector_error_model(decompose_errors=True)
    m=pymatching.Matching.from_detector_error_model(dem)
    sampler=c.compile_detector_sampler(seed=seed)
    counts=Counter()
    for start in range(0,shots,10000):
        n=min(10000,shots-start)
        ds,obs=sampler.sample(n,separate_observables=True)
        pred=m.decode_batch(ds)
        counts["failures"]+=int(np.sum(np.any(pred!=obs,axis=1)))
        counts["force_wrong_failure"]+=int(np.sum(np.any((1^pred)!=obs,axis=1)))
        counts["uncorrected_failure"]+=int(np.sum(np.any(obs,axis=1)))
        counts["nonzero_detector_shots"]+=int(np.sum(np.any(ds,axis=1)))
    return {**counts,"basis":basis,"distance":d,"rounds":d,"physical_parameter":p,
            "shots":shots,"seed":seed,"logical_rate":counts["failures"]/shots,
            "physical_qubits_used":len(c.get_final_qubit_coordinates()),"allocated_index_range":c.num_qubits,
            "detectors":c.num_detectors,"dem_edges":m.num_edges,
            "circuit_sha256":hashlib.sha256(str(c).encode()).hexdigest(),
            "dem_sha256":hashlib.sha256(str(dem).encode()).hexdigest()}

def css_decoder(paulis):
    # code parity-check columns are distinct nonzero 3-bit vectors.
    a=b=0
    px=pz=0
    for i,e in enumerate(paulis,1):
        if e&1: a^=i; px^=1
        if e&2: b^=i; pz^=1
    # after correction residual is in Hamming kernel; odd parity indexes logical coset.
    return (px^bool(a)) | ((pz^bool(b))<<1)

def css_census():
    sectors=[Counter() for _ in range(4)]
    for es in itertools.product(range(4),repeat=7):
        sectors[css_decoder(es)][tuple(es.count(i) for i in range(4))]+=1
    assert sum(sum(c.values()) for c in sectors)==4**7
    return sectors

def step(probs,counts):
    return tuple(sum(Fraction(n)*math.prod(p**k for p,k in zip(probs,exps))
                     for exps,n in c.items()) for c in counts)

def ceil_decimal(x,n=24):
    base=10**n; top=(x.numerator*base+x.denominator-1)//x.denominator
    return f"{top//base}.{top%base:0{n}d}"

def css_certificate():
    counts=css_census()
    # all weights <=1 recover identity; not all weight-2 errors do.
    assert css_decoder([0]*7)==0
    for i in range(7):
        for e in range(1,4):
            es=[0]*7; es[i]=e; assert css_decoder(es)==0
    assert css_decoder([1,1,0,0,0,0,0])!=0
    result=[]
    for p in (Fraction(1,1000),Fraction(1,100),Fraction(1,20)):
        probs=(1-p,p/3,p/3,p/3)
        stages=[]
        for level in range(1,4):
            probs=step(probs,counts)
            assert sum(probs)==1
            q=1-probs[0]
            N=100000
            bound=min(Fraction(1),N*q)
            # upper bound only; evaluating exact joint powers would inflate integers enormously.
            stages.append({"level":level,"physical_data_per_logical":7**level,"physical_data_for_100k_logical":N*7**level,
                "logical_any_pauli_upper":ceil_decimal(q),"100k_joint_failure_union_upper":ceil_decimal(bound),
                "exact_probability_sha256":hashlib.sha256(f"{q.numerator}/{q.denominator}".encode()).hexdigest(),
                "joint_lt_0_05_percent":bound<Fraction(1,2000)})
        result.append({"physical_depolarization":str(p),"stages":stages})
    return {"scope":"Independent single-shot data depolarizing Pauli errors; concatenated [[7,1,3]] CSS, ideal syndrome and recovery and no gates or measurement faults. Not circuit-level guarantee.",
            "exact_error_patterns_per_level":4**7,"single_errors_corrected":21,
            "wrong_two_error_control_rejected":True,"independent_block_composition":result}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--shots",type=int,default=200000)
    parser.add_argument("--config",default="full",choices=["full","quick"])
    args=parser.parse_args()
    import stim,pymatching
    plans=[(b,d,p) for b in ["x","z"] for d,p in
       ([(3,.001),(5,.001),(7,.001),(7,.005)] if args.config=="full" else [(3,.001),(5,.001)])]
    start=time.monotonic()
    rows=[]
    for j,(b,d,p) in enumerate(plans):
        row=surface(b,d,p,args.shots,314159265+j)
        row["simultaneous_95pct_one_sided_upper"]=upper(row["failures"],args.shots,.05/len(plans))
        row["per_logical_lt_0_05_percent"]=row["simultaneous_95pct_one_sided_upper"]<.0005
        row["100k_union_upper_from_sample"]=min(1,100000*row["simultaneous_95pct_one_sided_upper"])
        rows.append(row); print(json.dumps(row),flush=True)
    result={"scope":"Circuit-level rotated surface memory, independent synthetic gate, idle-data, reset and readout noise; matching decoder; memory X/Z separately, not universal logical computation.",
      "versions":{"stim":stim.__version__,"pymatching":pymatching.__version__},
      "confidence":"Exact one-sided Clopper-Pearson with Bonferroni correction across planned rows (familywise 95%).",
      "circuit_rows":rows,"perfect_recovery_composition":css_certificate(),"elapsed_seconds":time.monotonic()-start}
    args.out.write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__": main()
