from quantum import *
from realize import *
from closure import compress,verify as verify_closure,lift
import json,sys,time,hashlib
from collections import Counter
SEED=5871493

def predict_all(m,alpha,h):
    vals={}
    def rec(v,w):
        vals[w]=dot(v,m.final) if v else ZERO
        if len(w)<h:
            for a in range(alpha):rec(matvec(v,m.matrices[a]) if v else (),w+(a,))
    rec(m.initial,())
    return vals

def main():
    rng=Random(SEED)
    groups={}
    groups["one_wire"]=[Circuit(1,((rng.choice(("H","X")),0),(rng.choice(("T","TD","S","SD","Z")),0)),rng.randrange(2),rng.randrange(2),rng.randrange(2)) for _ in range(16)]
    groups["two_wire_entangled"]=[Circuit(2,((rng.choice(("H","T","TD")),0),(rng.choice(("CX","CZ")),0,1)),rng.randrange(4),rng.randrange(4),rng.randrange(4)) for _ in range(16)]
    groups["three_wire_spectators"]=[Circuit(3,((rng.choice(("H","X")),1),(rng.choice(("T","TD","S")),1)),rng.randrange(8),rng.randrange(8),5|2*rng.randrange(2)) for _ in range(16)]
    groups["two_wire_mixed"]=[Circuit(2,(("H",rng.randrange(2)),(rng.choice(("H","T","TD","X")),rng.randrange(2))),rng.randrange(4),rng.randrange(4),rng.randrange(4)) for _ in range(16)]
    rows=[]
    for group,devices in groups.items():
        for i,c in enumerate(devices):
            truth={w:c.observe(w) for w in words(2,9)}
            closure=compress(c);assert verify_closure(c,closure)
            preds=predict_all(closure["model"],2,9)
            assert all(y==preds[w] for w,y in truth.items())
            for name in ("amplitude","probability"):
                obs=c.observe if name=="amplitude" else lambda w:c.observe(w).abs2()
                a=Access(obs,180);t=time.perf_counter()
                r=learn(a,Random(SEED+100000*i+list(groups).index(group)),2,7,125,55)
                t=time.perf_counter()-t
                m=r["model"];admit=bool(m is not None and verify(r,2,7) and r["bound"]<=12)
                if admit:
                    pred=predict_all(m,2,9)
                    wrong7=sum(pred[w]!=(y if name=="amplitude" else y.abs2()) for w,y in truth.items() if len(w)<=7)
                    wrong9=sum(pred[w]!=(y if name=="amplitude" else y.abs2()) for w,y in truth.items())
                    wrongprob=sum((pred[w].abs2() if name=="amplitude" else pred[w])!=y.abs2() for w,y in truth.items())
                else:wrong7=wrong9=wrongprob=None
                digest=lambda values:hashlib.sha256(json.dumps([v.wire() for v in values],separators=(",",":")).encode()).hexdigest()
                truth_digest=digest(y if name=="amplitude" else y.abs2() for y in truth.values())
                model_digest=digest(pred[w] for w in truth) if admit else None
                rows.append(dict(group=group,method=name,truth_digest=truth_digest,model_digest=model_digest,status=r["status"],admit=admit,rank=r["rank"],closure_rank=closure["rank"],full_dim=1<<c.qubits,reads=len(a.cache),cost=4*len(a.cache)+a.steps,wrong7=wrong7,wrong9=wrong9,wrongprob9=wrongprob,bound=r["bound"],elapsed=t))
    summary={}
    for group in groups:
        summary[group]={}
        for name in ("amplitude","probability"):
            x=[r for r in rows if r["group"]==group and r["method"]==name]
            summary[group][name]=dict(admitted=sum(r["admit"] for r in x),exact9=sum(r["wrong9"]==0 for r in x),exact_prob9=sum(r["wrongprob9"]==0 for r in x),violations=sum(r["admit"] and r["wrong7"]>r["bound"] for r in x),mean_reads=sum(r["reads"] for r in x)/len(x),mean_rank=sum(r["rank"] for r in x)/len(x),statuses=dict(Counter(r["status"] for r in x)))
    return dict(seed=SEED,summary=summary,rows=rows)
if __name__=="__main__":
 r=main();print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
 if len(sys.argv)>1:
  with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
