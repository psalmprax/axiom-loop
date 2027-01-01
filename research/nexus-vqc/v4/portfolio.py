"""Incremental, exact-verified classifier portfolio under equal wall budgets.
Training work and every oracle comparison are charged to the adaptive arm.
A finite set of exact kernels; no claim of general recursive self-improvement.
"""
import json,hashlib,time,statistics
from functools import lru_cache
from pathlib import Path
import numpy as np
from axiom_loop.vqc.hybrid import Categorical,_thresholds
from axiom_gtc.exact_frame_simulator import Cyclo
HERE=Path(__file__).parent
BUDGET_NS=150_000_000
COUNT=32768
METHODS=('native','binary','search','compare','where')

@lru_cache(maxsize=32)
def reference_cutoffs(weights):
    # Independent integer oracle for this preregistered fixture (not the
    # production Cyclo threshold builder). All masses are positive integers.
    assert all(w.exp==0 and w.coeffs[1:]==(0,0,0) and w.coeffs[0]>0 for w in weights)
    raw=[w.coeffs[0] for w in weights];den=sum(raw);cuts=[];prefix=0
    for v in raw[:-1]:
        prefix+=v
        cut,rem=divmod(prefix*(1<<64),den)
        assert not rem
        cuts.append(cut)
    a=np.asarray(cuts,dtype=np.uint64);a.flags.writeable=False
    return a

def independent(c,tape):
    a=reference_cutoffs(c.weights);words=np.asarray(c.words,dtype=np.uint64)
    if len(a)==1:return np.where(tape>=a[0],words[1],words[0])
    return words[np.searchsorted(a,tape,side='right')]

def execute(c,tape,method):
    if method=='where':return independent(c,tape)
    return c.decode_tape(tape,np.random.default_rng(42),native=method in ('native','binary'),method='compare' if method=='compare' else 'binary' if method=='binary' else 'search')

def make(k):
    # Dyadic equal or nonuniform distribution; intentionally vary alphabet
    # so the best dispatch may change. CDF cutoffs exactly aligned.
    words=tuple(i*0x10203 for i in range(k))
    weights=tuple(Cyclo((1 if j<k//2 else 3,0,0,0)) for j in range(k))
    return Categorical(words,weights)

def calibrate(c,seed):
    # Cost feedback measures the whole verified batch, not a cheap isolated
    # kernel. One warm-up and two interleaved full-batch observations.
    times={m:[] for m in METHODS}
    for r in range(3):
        for m in METHODS[r:]+METHODS[:r]:
            start=time.perf_counter_ns()
            tape=np.random.default_rng(seed+r).bit_generator.random_raw(COUNT)
            a=execute(c,tape,m);ref=independent(c,tape)
            if not np.array_equal(a,ref):raise ArithmeticError("candidate rejected")
            hashlib.sha256(a.tobytes()).digest()
            if r:times[m].append(time.perf_counter_ns()-start)
    med={m:int(statistics.median(t)) for m,t in times.items()}
    return min(med,key=med.get),med,len(METHODS)*3*COUNT

def run_arm(c,k,seed,arm,memory):
    start=time.perf_counter_ns();deadline=start+BUDGET_NS;training=0;med={};training_ns=0
    key=str(k)
    if arm=='adaptive':
        if key not in memory:
            m,med,training=calibrate(c,seed-100000);memory[key]=m
            training_ns=time.perf_counter_ns()-start
        method=memory[key]
    else:method=arm
    rng=np.random.default_rng(seed);completed=0;h=hashlib.sha256();overrun=0
    while time.perf_counter_ns()<deadline:
        tape=rng.bit_generator.random_raw(COUNT)
        out=execute(c,tape,method);ref=independent(c,tape)
        if not np.array_equal(out,ref):raise ArithmeticError("holdout mismatch")
        trial=h.copy();trial.update(out.tobytes())
        now=time.perf_counter_ns()
        if now>deadline:overrun=now-deadline;break
        h=trial;completed+=1
    elapsed=time.perf_counter_ns()-start
    return dict(method=method,training_words=training,training_ns=training_ns,
        completed_verified_words=completed*COUNT,completed_batches=completed,elapsed_ns=elapsed,
        overrun_ns=overrun,training_medians_ns=med,checked_sha256=h.hexdigest())

def run():
    memory={};rows=[]
    # Shared episode sequence and seed; train once per new alphabet; later
    # episodes reuse exact method choice. All arms get the same wall deadline.
    for i,k in enumerate((2,8,32,128,2,8,32,128,2,8,32,128)):
        c=make(k);_thresholds(c.weights)
        seed=20274000+i
        arms=('native','binary','search','compare','where','adaptive')
        order=arms[i%len(arms):]+arms[:i%len(arms)]
        result={a:run_arm(c,k,seed,a,memory) for a in order}
        rows.append(dict(episode=i,alphabet=k,seed=seed,arms=result))
        print(i,k,{a:r['completed_verified_words'] for a,r in result.items()},result['adaptive']['method'],flush=True)
    total={a:sum(r['arms'][a]['completed_verified_words'] for r in rows) for a in arms}
    fixed=max((a for a in arms if a!='adaptive'),key=total.get)
    paired=[r['arms']['adaptive']['completed_verified_words']-r['arms'][fixed]['completed_verified_words'] for r in rows]
    # Predeclared strict engineering gate; not a statistical guarantee.
    gate=total['adaptive']>=1.05*total[fixed] and sum(x>0 for x in paired)>=9
    return dict(schema='vqc-v4-bounded-portfolio/v1',budget_ns_per_arm_episode=BUDGET_NS,words_per_batch=COUNT,
        training_cost_included=True,oracle_cost_included=True,training_policy='verified whole batch timing with independent integer oracle',episodes=rows,best_fixed=fixed,
        totals=total,paired_wins=sum(x>0 for x in paired),paired_losses=sum(x<0 for x in paired),
        adaptive_to_best_fixed=total['adaptive']/total[fixed],promotion_gate=gate,
        learned_policy=memory,structural_native_vs_binary=total['native']/total['binary'],scope='finite exact kernel selection; independent seed streams; CPU wall budgets; no general RSI claim')
if __name__=='__main__':
    out=run();(HERE/'evidence'/'portfolio.json').write_text(json.dumps(out,indent=2)+'\n')
    print({k:v for k,v in out.items() if k!='episodes'},flush=True)
