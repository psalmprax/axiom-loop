"""Fresh stricter-risk panel. 18 planning plus 55 independent validation draws."""
from competitive import *
from collections import Counter
import json,sys
SEED=480332719
def main():
    rng=Random(SEED)
    population=universe()
    groups={l:[m for m,label,_ in population if label==l] for l in ("moore3","modular","delayed","substring")}
    out={}
    rows=[]
    for label in (*groups,"random_outside","rare_outside"):
        for i in range(32):
            if label in groups:truth=rng.choice(groups[label])
            elif label=="rare_outside":truth=delay_model(tuple(rng.randrange(2) for _ in range(9)))
            else:
                while True:
                    n=rng.randrange(4,9)
                    truth=canonical(tuple(rng.randrange(2) for _ in range(n)),tuple(tuple(rng.randrange(n) for _ in A) for _ in range(n)))
                    if len(truth.outputs)>3 and all(truth!=m for m,_,_ in population):break
            a=ExactAccess(truth.predict,73)
            r=compete(a,Random(rng.getrandbits(128)),18,55,False)
            admit=authorize_risk(r) if r["model"] else False
            err=sum(r["model"].predict(w)!=truth.predict(w) for w in domain()) if admit else None
            beyond=sum(r["model"].predict(w)!=truth.predict(w) for w in words(A,10)) if admit else None
            rows.append(dict(group=label,admitted=admit,status=r["status"],errors8=err,errors10=beyond,upper=r["upper"],reads=a.reads,cost=4*a.reads+a.symbol_steps))
        q=[r for r in rows if r["group"]==label]
        out[label]=dict(admitted=sum(r["admitted"] for r in q),correct8=sum(r["errors8"]==0 for r in q),correct10=sum(r["errors10"]==0 for r in q),violations=sum(r["admitted"] and r["errors8"]>r["upper"] for r in q),max_upper=max((r["upper"] for r in q if r["admitted"]),default=None),mean_reads=sum(r["reads"] for r in q)/len(q),mean_cost=sum(r["cost"] for r in q)/len(q))
    return dict(seed=SEED,summary=out,rows=rows)
if __name__=="__main__":
    r=main();print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
