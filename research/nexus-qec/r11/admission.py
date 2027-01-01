"""Independent confirmation readout with simultaneous one-sided confidence bounds."""
import json,math
from pathlib import Path
from scipy.stats import beta

def assess(receipt,confidence=.95):
    if not 0<confidence<1:raise ValueError("confidence")
    jobs=[json.loads(j["result"])for j in receipt["jobs"]if j["state"]=="complete"and j["seed"]in receipt["fresh_panel_seeds"]]
    if len(jobs)!=2 or {x["config"]["architecture"] for x in jobs}!={-1,1}:raise ValueError("fresh panel census")
    baseline=next(x for x in jobs if x["config"]["architecture"]==-1)
    candidate=next(x for x in jobs if x["config"]["architecture"]==1)
    if baseline["seed"]!=candidate["seed"] or set(baseline["strata"])!=set(candidate["strata"]):raise ValueError("panel pairing")
    alpha=(1-confidence)/(2*len(baseline["strata"]))
    rows=[]
    for k in sorted(baseline["strata"]):
        b=baseline["strata"][k];c=candidate["strata"][k]
        if b["shots"]!=c["shots"] or not all(type(x["fails"])is int and 0<=x["fails"]<=x["shots"]for x in (b,c)):raise ValueError("panel census")
        n=b["shots"];x=b["fails"];y=c["fails"]
        lo=0. if x==0 else float(beta.ppf(alpha,x,n-x+1))
        hi=1. if y==n else float(beta.ppf(1-alpha,y+1,n-y))
        rows.append(dict(stratum=k,shots=n,baseline_failures=x,candidate_failures=y,baseline_lower=lo,candidate_upper=hi,separated=hi<lo))
    rb,rc=baseline["resources"],candidate["resources"]
    resource_nonworse=set(rb)==set(rc) and all(rc[k]<=rb[k]for k in rb)
    return dict(scope="simultaneous Bonferroni one-sided Clopper-Pearson model-sampling bounds; no device reliability or general RSI claim",
                confidence=confidence,seed=baseline["sampling_seed"],rows=rows,baseline=rb,candidate=rc,
                admission=receipt["state"]=="admitted" and resource_nonworse and all(x["separated"]for x in rows))
