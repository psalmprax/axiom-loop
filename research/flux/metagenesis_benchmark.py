"""Frozen synthetic panel. Truth exclusively in benchmark oracles/scoring."""
from itertools import product
from random import Random
from dataclasses import asdict
from collections import Counter
import json,time,sys,hashlib
from genesis import laws,infer,close_words
from metagenesis import ExactAccess,ShotAccess,infer_context,Moore,words,audit_operation

ALPHA=(0,1)
H=5;BUDGET=96
PANEL_SEED=72934011
def machine(kind,seed):
    r=Random(seed)
    n=r.randrange(2,7)
    if kind=="delayed":
        # Hidden stages, first and early histories have same observation.
        tr=tuple((min(i+1,n-1),0) for i in range(n))
        out=tuple(int(i==n-1) for i in range(n))
    elif kind=="modular":
        tr=tuple(((i+1)%n,(i+2)%n) for i in range(n))
        out=tuple(int(i==r.randrange(n)) for i in range(n))
        if not any(out):out=(1,)+out[1:]
    else:
        tr=tuple((r.randrange(n),r.randrange(n)) for _ in range(n))
        out=tuple(r.randrange(2) for _ in range(n))
        if len(set(out))<2:out=(1-out[0],)+out[1:]
    return Moore(ALPHA,out,tr)
def r9_baseline(oracle):
    a=ExactAccess(oracle,BUDGET)
    reps,edges=close_words((),ALPHA,lambda w,x:w+(x,),a)
    m=Moore(ALPHA,tuple(a(w) for w in reps),tuple(tuple(edges[i,x] for x in ALPHA) for i in range(len(reps))))
    return m,a.reads
def mismatches(m,oracle,lo,hi):
    if m is None:return None
    return sum(m.predict(w)!=oracle(w) for n in range(lo,hi+1) for w in product(ALPHA,repeat=n))
def exact_panel():
    rows=[];rng=Random(PANEL_SEED)
    for kind in ("delayed","modular","random"):
        for i in range(32):
            seed=rng.getrandbits(48);truth=machine(kind,seed);oracle=truth.predict
            old,old_reads=r9_baseline(oracle)
            access=ExactAccess(oracle,BUDGET);start=time.perf_counter();r=infer_context(access,ALPHA,H);elapsed=time.perf_counter()-start
            cert_bad=mismatches(r.model,oracle,0,r.horizon) if r.horizon>=0 else None
            if cert_bad is not None:assert cert_bad==0
            rows.append(dict(kind=kind,seed=seed,hidden_states=len(truth.outputs),r9_reads=old_reads,r9_states=len(old.outputs),
                 r9_error_h5=mismatches(old,oracle,0,H),r9_error_held=mismatches(old,oracle,H+1,8),
                 r10_status=r.status,r10_horizon=r.horizon,r10_states=len(r.model.outputs) if r.model else 0,
                 r10_reads=r.reads,r10_symbol_steps=r.symbol_steps,r10_errors_certified=cert_bad,
                 r10_error_held=mismatches(r.model,oracle,H+1,8),r10_counterexamples=len(r.counterexamples),elapsed=elapsed,
                 witnesses=[list(w) for w in r.counterexamples]))
    return rows
def operation_panel():
    rows=[];rng=Random(PANEL_SEED+1);T=laws()
    for i in range(64):
        t=T[rng.randrange(len(T))]
        for kind in ("associative","hidden_mutation"):
            truth=list(t)
            p,trace=infer(lambda a,b:truth[4*a+b])
            if kind=="hidden_mutation":
                cell=rng.choice(sorted(set(range(16))-{q for q,_,_ in trace}));truth[cell]=(truth[cell]+rng.randrange(1,4))%4
            oracle=lambda a,b:truth[4*a+b]
            pred,trace=infer(oracle)
            row={"kind":kind,"r9_reads":len(trace),"r9_wrong":tuple(truth)!=pred}
            for cap in (8,12,16):
                r=audit_operation(oracle,cap);row["r10_"+str(cap)]={"status":r["status"],"reads":r["reads"],
                    "wrong":r["table"] is not None and tuple(truth)!=r["table"],"contradiction":bool(r["contradictions"])}
                assert not row["r10_"+str(cap)]["wrong"]
            rows.append(row)
    return rows
def noisy_panel():
    rows=[];rng=Random(PANEL_SEED+2)
    for noise in (.05,.15,.30,.45):
        for i in range(24):
            seed=rng.getrandbits(48);truth=machine(("delayed","modular","random")[i%3],seed)
            sr=Random(seed^0x975da)
            oracle=lambda w:truth.predict(w)^(sr.random()<noise)
            a=ShotAccess(oracle,BUDGET,.05,(16,32,64,128));r=infer_context(a,ALPHA,H)
            err=mismatches(r.model,truth.predict,0,r.horizon) if r.horizon>=0 else None
            rows.append({"noise":noise,"seed":seed,"status":r.status,"horizon":r.horizon,"distinct":r.reads,
               "shots":r.preparations,"symbol_steps":r.symbol_steps,"certified_errors":err,
               "classified_wrong":sum(a.cache[w]!=truth.predict(w) for w in a.cache)})
    return rows
def summarize(ex,op,no):
    return {"exact":dict(cases=len(ex),r9_h5_exact=sum(x["r9_error_h5"]==0 for x in ex),
       r9_held_exact=sum(x["r9_error_held"]==0 for x in ex),r10_h5_certified=sum(x["r10_status"]=="EXACT_HORIZON" for x in ex),
       r10_h5_certified_wrong=sum(x["r10_errors_certified"] not in (0,None) for x in ex),
       r10_held_exact=sum(x["r10_status"]=="EXACT_HORIZON" and x["r10_error_held"]==0 for x in ex),
       r10_mean_reads=sum(x["r10_reads"] for x in ex)/len(ex),r9_mean_reads=sum(x["r9_reads"] for x in ex)/len(ex),
       r10_mean_states=sum(x["r10_states"] for x in ex)/len(ex),r10_refusals=sum(x["r10_status"]=="ABSTAIN" for x in ex),
       counterexamples=sum(x["r10_counterexamples"] for x in ex),r10_mean_symbol_steps=sum(x["r10_symbol_steps"] for x in ex)/len(ex)),
     "operations":{k:{ "cases":sum(x["kind"]==k for x in op),"r9_wrong":sum(x["r9_wrong"] for x in op if x["kind"]==k),
        **{str(cap):dict(complete=sum(x["r10_"+str(cap)]["status"]=="EXACT_TABLE" for x in op if x["kind"]==k),
           wrong=sum(x["r10_"+str(cap)]["wrong"] for x in op if x["kind"]==k),
           contradictions=sum(x["r10_"+str(cap)]["contradiction"] for x in op if x["kind"]==k))
           for cap in (8,12,16)}} for k in ("associative","hidden_mutation")},
     "noise":{str(p):dict(cases=sum(x["noise"]==p for x in no),
          certified=sum(x["noise"]==p and x["status"]=="STATISTICAL_HORIZON" for x in no),
          abstained=sum(x["noise"]==p and x["status"]=="ABSTAIN" for x in no),
          wrong_certified=sum(x["noise"]==p and x["certified_errors"] not in (0,None) for x in no),
          classified_wrong=sum(x["classified_wrong"] for x in no if x["noise"]==p),
          mean_shots=sum(x["shots"] for x in no if x["noise"]==p)/24) for p in (.05,.15,.30,.45)}}
if __name__=="__main__":
    ex=exact_panel();op=operation_panel();no=noisy_panel();s=summarize(ex,op,no)
    print(json.dumps(s,indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],"x") as f:json.dump(dict(summary=s,exact=ex,operation=op,noisy=no),f,indent=2)
