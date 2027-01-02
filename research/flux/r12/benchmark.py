from structural import *
from competitive import universe,compete,authorize_risk,delay_model
from collections import Counter
import json,sys
SEED=147892331
def main():
    rng=Random(SEED)
    groups={}
    U=universe()
    for label in ("moore3","modular","delayed","substring"):
        pop=[m for m,l,_ in U if l==label];groups[label]=[rng.choice(pop) for _ in range(24)]
    for d in (3,4,5,6):
        group=[]
        while len(group)<24:
            m=Linear(rng.randrange(1,1<<d),tuple(tuple(rng.randrange(1<<d) for _ in range(d)) for _ in A),rng.randrange(1,1<<d))
            signature=tuple(m.predict(w) for w in domain())
            if not any(signature==sig for _,_,sig in U):group.append(m)
        groups[f"gf2_dim{d}"]=group
    groups["rare_outside"]=[delay_model(tuple(rng.randrange(2) for _ in range(9))) for _ in range(24)]
    rows=[]
    for label,models in groups.items():
        for i,truth in enumerate(models):
            for budget in (73,205):
                train=budget-55
                for name in ("R11","R12"):
                    a=ExactAccess(truth.predict,budget)
                    arng=Random(SEED+100000*i+list(groups).index(label))
                    if name=="R11":r=compete(a,arng,train,55,False);admit=bool(r["model"] and authorize_risk(r))
                    else:r=structural(a,arng,train,55);admit=risk_admitted(r)
                    m=r["model"];err8=sum(m.predict(w)!=truth.predict(w) for w in domain()) if admit else None
                    err10=sum(m.predict(w)!=truth.predict(w) for w in words(A,10)) if admit else None
                    rows.append(dict(group=label,method=name,budget=budget,status=r["status"],admit=admit,err8=err8,err10=err10,upper=r["upper"],rank=r.get("rank"),reads=a.reads,cost=4*a.reads+a.symbol_steps))
    summary={}
    for budget in (73,205):
        summary[str(budget)]={}
        for label in groups:
            result={}
            for name in ("R11","R12"):
                a=[r for r in rows if r["budget"]==budget and r["group"]==label and r["method"]==name]
                result[name]=dict(admitted=sum(r["admit"] for r in a),exact8=sum(r["err8"]==0 for r in a),exact10=sum(r["err10"]==0 for r in a),bad_bound=sum(r["admit"] and r["err8"]>r["upper"] for r in a),mean_reads=sum(r["reads"] for r in a)/len(a),mean_cost=sum(r["cost"] for r in a)/len(a),statuses=dict(Counter(r["status"] for r in a)))
            summary[str(budget)][label]=result
    return dict(seed=SEED,summary=summary,rows=rows)
if __name__=="__main__":
    r=main();print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
