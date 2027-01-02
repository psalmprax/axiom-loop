from competitive import *
from collections import Counter
import json,time,sys
SEED=318710443
def main():
    rng=Random(SEED)
    groups={}
    groups["moore3"]=[rng.choice(family()) for _ in range(48)]
    for label in ("modular","delayed","substring"):
        pop=[m for m,l,_ in universe() if l==label]
        groups[label]=[rng.choice(pop) for _ in range(48)]
    random_models=[]
    while len(random_models)<48:
        n=rng.randrange(4,9)
        m=canonical(tuple(rng.randrange(2) for _ in range(n)),tuple(tuple(rng.randrange(n) for _ in A) for _ in range(n)))
        if len(m.outputs)>3 and all(m!=x for x,_,_ in universe()):random_models.append(m)
    groups["random_outside"]=random_models
    groups["rare_outside"]=[delay_model(tuple(rng.randrange(2) for _ in range(9))) for _ in range(48)]
    rows=[]
    holdout=tuple(words(A,10))
    for label,models in groups.items():
        for i,truth in enumerate(models):
            for name in ("R10","R11 unweighted","R11 cost-aware"):
                a=ExactAccess(truth.predict,32);start=time.perf_counter()
                if name=="R10":r=conditional_discovery(a,3)
                else:r=compete(a,Random(SEED+100000*i+list(groups).index(label)),cost_aware=name.endswith("cost-aware"))
                elapsed=time.perf_counter()-start
                model=r["model"];err=None if model is None else sum(model.predict(w)!=truth.predict(w) for w in holdout)
                domerr=None if model is None else sum(model.predict(w)!=truth.predict(w) for w in domain())
                if name!="R10" and model is not None:assert verify(r)
                rows.append(dict(group=label,method=name,status=r["status"],reads=a.reads,steps=a.symbol_steps,cost=4*a.reads+a.symbol_steps,errors10=err,errors8=domerr,upper=r.get("upper"),remaining=r.get("remaining"),elapsed=elapsed))
    out={}
    for label in groups:
        out[label]={}
        for name in ("R10","R11 unweighted","R11 cost-aware"):
            a=[r for r in rows if r["group"]==label and r["method"]==name]
            accept=[r for r in a if r["errors10"] is not None]
            out[label][name]=dict(status=dict(Counter(r["status"] for r in a)),correct10=sum(r["errors10"]==0 for r in accept),wrong10=sum(r["errors10"]>0 for r in accept),mean_cost=sum(r["cost"] for r in a)/len(a),mean_cost_admitted=sum(r["cost"] for r in accept)/max(1,len(accept)),wrong8=sum(r["errors8"]>0 for r in accept),bound_violations=sum(r["upper"] is not None and r["errors8"]>r["upper"] for r in accept),max_upper=max((r["upper"] for r in accept if r["upper"] is not None),default=None))
    return {"seed":SEED,"universe":dict(Counter(l for _,l,_ in universe())),"summary":out,"rows":rows}
if __name__=="__main__":
    r=main();print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
