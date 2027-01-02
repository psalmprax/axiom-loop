"""Fresh model-bound assumption challenge. Conditional outcomes are not physical proofs."""
from random import Random
from itertools import product
from collections import Counter
import json,time,sys
from metagenesis import Moore,ExactAccess,infer_context,words
from metagenesis_version_space import family,canonical,conditional_discovery,ALPHA
SEED=902318443
def errors(a,b,h=10):
    return sum(a.predict(w)!=b.predict(w) for w in words(ALPHA,h))
def main():
    rng=Random(SEED);models=family();rows=[]
    # Distinct candidate signatures over product-bound words independently checked.
    signatures={tuple(m.predict(w) for w in words(ALPHA,8)) for m in models}
    assert len(signatures)==len(models)==1054
    for kind in ("in_family","delayed_outside","random_outside"):
        for i in range(64):
            if kind=="in_family":truth=rng.choice(models)
            elif kind=="delayed_outside":
                n=rng.randrange(5,9);truth=Moore(ALPHA,(0,)*(n-1)+(1,),tuple((min(n-1,s+1),0) for s in range(n)))
            else:
                while True:
                    n=rng.randrange(4,8);out=tuple(rng.randrange(2) for _ in range(n))
                    tr=tuple((rng.randrange(n),rng.randrange(n)) for _ in range(n))
                    truth=canonical(out,tr)
                    if len(truth.outputs)>3:break
            a=ExactAccess(truth.predict,32);start=time.perf_counter();r=conditional_discovery(a,3);elapsed=time.perf_counter()-start
            m=r["model"];wrong=None if m is None else errors(m,truth)
            if m is not None:assert all(m.predict(w)==truth.predict(w) for w in words(ALPHA,r["tested_horizon"]))
            if kind=="in_family" and m is not None:assert wrong==0
            rows.append(dict(kind=kind,truth_states=len(truth.outputs),status=r["status"],validated_horizon=r["tested_horizon"],
             reads=r["reads"],discovery_reads=r["discovery_reads"],symbol_steps=a.symbol_steps,wrong_through_10=wrong,elapsed=elapsed))
    summary={}
    for kind in ("in_family","delayed_outside","random_outside"):
        r=[x for x in rows if x["kind"]==kind];accepted=[x for x in r if x["status"]=="CONDITIONAL_FAMILY"]
        summary[kind]=dict(cases=len(r),statuses=dict(Counter(x["status"] for x in r)),mean_reads=sum(x["reads"] for x in r)/len(r),
          mean_discovery_reads=sum(x["discovery_reads"] for x in r)/len(r),conditional_wrong=sum(x["wrong_through_10"] not in (0,None) for x in accepted),
          conditional_correct=sum(x["wrong_through_10"]==0 for x in accepted))
    return dict(model_count=len(models),signature_bound=8,summary=summary,rows=rows)
if __name__=="__main__":
    r=main();print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
