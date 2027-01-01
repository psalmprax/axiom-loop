"""Post-R3 structural coverage challenge, separately locked; no model refit."""
from __future__ import annotations
from pathlib import Path
import hashlib,json,random
from . import learning as r2
from . import learning_r3 as r3
from .learning_fixtures import field
from .learning_r3_fixtures import canon

LOCK="92854be9954c96fdfd97cfa947497400b71bbad59db5975a03016d59079ab1c6"
def panel():
    result=[]
    families=("dense_column_cross","dense_row_cross","dense_column_extra","dense_corrupt_extra")
    for fidx,f in enumerate(families):
        for k in range(12):
            n=12 if k%2==0 else 24;seed=6182400+fidx*1000+k
            rng=random.Random(seed);fun,T=field(n,seed+50000,k%3==0,9+k%3)
            row=rng.randrange(n);cols=rng.sample(range(n),2+k%3)
            O=[[T[i][j]if i==row or j in cols else None for j in range(n)]for i in range(n)]
            corrupted=[]
            if f in ("dense_column_extra","dense_corrupt_extra"):
                extra=[(i,j)for i in range(n)for j in range(n)if i!=row and j not in cols]
                for i,j in rng.sample(extra,4):O[i][j]=T[i][j]
                if f=="dense_corrupt_extra":
                    i,j=next((i,j)for i,j in extra if O[i][j]is not None)
                    O[i][j]^=rng.randrange(1,1<<n);corrupted=[[i,j]]
            if f=="dense_row_cross":
                O=r3.transpose(O);T=r3.transpose(T)
            pairs=[]
            h=random.Random(seed+80000)
            for _ in range(8):
                a,b=h.randrange(1<<n),h.randrange(1<<n)
                pairs.append([a,b,fun(b,a)if f=="dense_row_cross"else fun(a,b)])
            result.append({"case_id":f"{f}-{k:02d}","family":f,"degree":n,"observed":O,
                           "truth":T,"pairs":pairs,"corrupted":corrupted})
    return {"schema":"nexus-r3-covariant-coverage/1","cases":result}

def run_study(repos):
    out=Path(repos["study_output"]).resolve()
    if r3.P.resolve()in out.parents or out==r3.P.resolve():raise ValueError("protected output")
    out.mkdir(parents=True,exist_ok=True)
    raw=canon(panel())
    if hashlib.sha256(raw).hexdigest()!=LOCK:raise ValueError("challenge fixture commitment")
    (out/"coverage-panel.json").write_bytes(raw)
    cases=json.loads(raw)["cases"]
    # Recover exact original R2 checkpoint from the original DEV, not from either R3 panel.
    prior=Path(repos["r3_learning_results"])
    res=json.loads((prior/"study.json").read_bytes())
    ck=r3.load_checkpoint(prior/"checkpoint.json",res["checkpoint_sha256"])
    base=res["old_r2_baseline"]
    pr,ap,field,sources=r2.modules(repos)
    plans=[{"r2_fixed":tuple((a,4)for a in base["portfolio_order"]),
            "r2_heuristic":((r2.heuristic_arm(c["observed"],base),8),),
            "r3_structural":r3.structural(c["observed"]),"r3_structural_early":r3.structural_early(c["observed"]),
            "r3_learned":r3.learned(c["observed"],ck,float(ck["penalty"]))}for c in cases]
    plan_sha=r2.write(out,"coverage-plans.json",{"checkpoint_sha256":res["checkpoint_sha256"],"fixture_sha256":LOCK,"plans":plans})
    # Execute only each distinct selected arm-budget pair exactly once per case.
    records=[]
    for c,pp in zip(cases,plans):
        routes={}
        for a,b in sorted({p for plan in pp.values()for p in plan}):
            routes[r3.key(a,b)]=r3.actual_row(c,a,b,pr,ap,field)
        records.append({"case_id":c["case_id"],"routes":routes})
    metrics={name:r3.stats(cases,records,[r3.outcome(r,p[name])for r,p in zip(records,plans)])for name in plans[0]}
    no_wrong=all(not m["wrong_certificates"]and not m["negative_qualifications"]for m in metrics.values())
    receipt={"passed":no_wrong,"scope":"Post-primary structural stress challenge designed around transposed field anchors; fresh, locked, no retraining or universal claim",
             "sources":sources,"fixture_sha256":LOCK,"plan_sha256":plan_sha,"checkpoint_sha256":res["checkpoint_sha256"],
             "actual_unique_route_calls":sum(len(r["routes"])for r in records),"cases":len(cases),"metrics":metrics,
             "post_primary_exploratory":True,"model_refit":False}
    r2.write(out,"coverage-receipts.json",records);r2.write(out,"coverage-study.json",receipt)
    return receipt
