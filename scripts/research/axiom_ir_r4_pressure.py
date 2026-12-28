"""Measurement-prioritized exact fixed-ledger redesign envelopes for R3."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from axiom_loop.ir.pressure import minimum_disturbance,verify_pressure
from axiom_loop.ir.weighted_pressure import minimum_weighted_disturbance,verify_weighted_pressure

PIN="e076ac1a68d7bf4abe7db371d513e00965902734609ae6fdad14f65f2e3f4388"


def study(ledger,r3):
    raw=ledger.read_bytes()
    if sha256(raw).hexdigest()!=PIN:raise ValueError("unrecognized ledger")
    rows=[(int(q),int(a),int(b),c) for q,a,b,c in map(str.split,raw.decode().splitlines())]
    iv=[(a,b) for _,a,b,_ in rows]; n=len(iv)+1;cap=49
    base=next(r for r in json.loads(r3.read_text())["rows"] if r["mode"]=="dedicated" and r["scratch_cap"]==cap)
    base_cut=base["witness"]["disturbed"]
    verify_pressure(iv,[],cap,base["witness"])
    hmr=[i for i,r in enumerate(rows) if r[-1]=="HMR"]
    subset,hmr_bound=minimum_disturbance([iv[i] for i in hmr],[],cap)
    result={"scope":"exact relaxed fixed-ledger whole-interval disturbance; not implemented quantum operations",
            "ledger_sha256":PIN,"scratch_cap":cap,"intervals":len(iv),
            "r3_witness_counts":dict(Counter(rows[i][-1] for i in base_cut)),
            "hmr_only_lower_bound":hmr_bound,"hmr_only_witness":subset,
            "hmr_subset_source_indices":hmr,"objectives":[]}
    for name in ("min_total_then_hmr","min_hmr_then_total"):
        weights=[n+int(c=="HMR") if name=="min_total_then_hmr" else 1+n*int(c=="HMR") for _,_,_,c in rows]
        witness,certificate=minimum_weighted_disturbance(iv,weights,cap)
        assert verify_weighted_pressure(iv,weights,cap,witness)==certificate
        typ=Counter(rows[i][-1] for i in witness["disturbed"])
        result["objectives"].append({"name":name,"primary_multiplier":n,"type_counts":dict(typ),**certificate,"witness":witness})
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("ledger","r3","receipt"):p.add_argument(name,type=Path)
    a=p.parse_args();r=study(a.ledger,a.r3)
    with a.receipt.open("x") as f:json.dump(r,f,separators=(",",":"));f.write("\n")
    print([(x["name"],x["type_counts"],x["minimum_weight_disturbed"]) for x in r["objectives"]],flush=True)
