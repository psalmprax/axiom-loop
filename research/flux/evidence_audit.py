from random import Random
from copy import deepcopy
from collections import Counter
import json,sys
from metagenesis import ExactAccess,ShotAccess,infer_context,Moore
from metagenesis_evidence import export_observations,verify_observations

def main():
    rng=Random(17019459);receipts=[];tamper=Counter()
    for noisy in (False,True):
        for i in range(24):
            n=rng.randrange(2,6);truth=Moore((0,1),tuple(int(s==n-1) for s in range(n)),tuple((min(n-1,s+1),0) for s in range(n)))
            noise=.08 if i<12 else .43
            a=ShotAccess(lambda w:truth.predict(w)^(rng.random()<noise),48,.05,(16,32,64,128)) if noisy else ExactAccess(truth.predict,48)
            cert=infer_context(a,(0,1),4);r=export_observations(a,cert);assert verify_observations(r)
            receipts.append(r)
            for name,mutate in [
              ("read_count",lambda q:q.update(reads=q["reads"]+1)),
              ("preparations",lambda q:q.update(preparations=q["preparations"]+1)),
              ("symbol_steps",lambda q:q.update(symbol_steps=q["symbol_steps"]+1)),
              ("horizon",lambda q:q.update(horizon=9999)),
              ("status",lambda q:q.update(status="UNBOUNDED"))]:
                q=deepcopy(r);mutate(q);assert not verify_observations(q);tamper[name]+=1
            if r["observations"]:
                q=deepcopy(r);q["observations"].append(deepcopy(q["observations"][0]));assert not verify_observations(q);tamper["duplicate"]+=1
            if "shot" in r:
                q=deepcopy(r);q["shot"]["terminal_counts"][0]["radius"]+=.01;assert not verify_observations(q);tamper["confidence_radius"]+=1
            if r["horizon"]>=0:
                q=deepcopy(r);q["model"]["outputs"][q["model"]["start"]]^=1;assert not verify_observations(q);tamper["model_output"]+=1
    summary={"receipts":len(receipts),"statuses":dict(Counter(r["status"] for r in receipts)),"tampered_refused":sum(tamper.values()),"tamper_types":dict(tamper)}
    print(json.dumps(summary,indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],"x") as f:json.dump(dict(summary=summary,receipts=receipts),f,indent=2)
if __name__=="__main__":main()
