from structural import *
from competitive import universe,compete,authorize_risk,delay_model
from portfolio import discover,portfolio_admitted
from collections import Counter
import json,sys
SEED=173881006
def main():
    rng=Random(SEED);U=universe();groups={}
    signatures={s for _,_,s in U}
    for l in ("moore3","modular","delayed","substring"):
        pop=[m for m,x,_ in U if x==l];groups[l]=[rng.choice(pop) for _ in range(32)]
    for d in (3,4,5,6):
        group=[]
        while len(group)<32:
            m=Linear(rng.randrange(1,1<<d),tuple(tuple(rng.randrange(1<<d) for _ in range(d)) for _ in A),rng.randrange(1,1<<d))
            if tuple(m.predict(w) for w in domain()) not in signatures:group.append(m)
        groups[f"gf2_dim{d}"]=group
    groups["rare_outside"]=[delay_model(tuple(rng.randrange(2) for _ in range(9))) for _ in range(32)]
    rows=[]
    for label,models in groups.items():
        for i,truth in enumerate(models):
            for name in ("R11","R12","R12 hybrid"):
                a=ExactAccess(truth.predict,205);ra=Random(rng.getrandbits(128))
                if name=="R11":r=compete(a,ra,150,55,False);ok=bool(r["model"] and authorize_risk(r))
                elif name=="R12":r=structural(a,ra,150,55);ok=risk_admitted(r)
                else:r=discover(a,ra,150,55);ok=portfolio_admitted(r)
                m=r["model"];e=sum(m.predict(w)!=truth.predict(w) for w in domain()) if ok else None
                e10=sum(m.predict(w)!=truth.predict(w) for w in words(A,10)) if ok else None
                rows.append(dict(group=label,method=name,status=r["status"],admit=ok,err8=e,err10=e10,upper=r["upper"],reads=a.reads,cost=4*a.reads+a.symbol_steps,route=r.get("route")))
    summary={}
    for l in groups:
        summary[l]={}
        for name in ("R11","R12","R12 hybrid"):
            a=[r for r in rows if r["group"]==l and r["method"]==name]
            summary[l][name]=dict(admitted=sum(r["admit"] for r in a),exact8=sum(r["err8"]==0 for r in a),exact10=sum(r["err10"]==0 for r in a),bad_bound=sum(r["admit"] and r["err8"]>r["upper"] for r in a),mean_reads=sum(r["reads"] for r in a)/len(a),mean_cost=sum(r["cost"] for r in a)/len(a),routes=dict(Counter(r["route"] for r in a)))
    return dict(seed=SEED,summary=summary,rows=rows)
if __name__=="__main__":
    r=main();print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
