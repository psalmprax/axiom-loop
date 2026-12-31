"""Proof-gated R4 continuation CLI. Keep the printed anchor in a trusted location."""
from pathlib import Path
import argparse,json,sys
import controller as c

def registry():
    import parallel_pass
    deps=tuple(c.ROOT/p for p in parallel_pass.PINS)
    return c.r3.default_registry()+[c.r3.Pass("parallel_components","1",parallel_pass.transform,deps)]
def make_selector():
    from selector import Selector
    model=c.ROOT/"qos-r4/selection/results/model.json"
    return Selector(json.loads(model.read_text()) if model.is_file() else None)
def main():
    p=argparse.ArgumentParser(description=__doc__);cmd=p.add_subparsers(dest="cmd",required=True)
    a=cmd.add_parser("adopt");a.add_argument("--checkpoint",required=True,type=Path);a.add_argument("--r3-db",required=True,type=Path);a.add_argument("--r3-receipt",required=True,type=Path);a.add_argument("--prior-anchor",type=Path);a.add_argument("--trusted-prior-sha");a.add_argument("--prior-certificate",type=Path)
    for n in ("resume","audit","recover","export"):
        a=cmd.add_parser(n);a.add_argument("--checkpoint",required=True,type=Path)
        if n!="audit":a.add_argument("--anchor",required=True)
        if n=="export":a.add_argument("--out",required=True,type=Path)
        if n=="resume":a.add_argument("--passes",type=int,default=64);g=a.add_mutually_exclusive_group();g.add_argument("--adaptive",action="store_true",help="opt-in advisory ordering; small holdout saved attempts but was not faster in wall time");g.add_argument("--fixed",action="store_true",help="default order")
    x=p.parse_args()
    if x.cmd=="adopt":
        r=json.loads(x.r3_receipt.read_text());r=r.get("receipt",r)
        a=json.loads(x.prior_anchor.read_text())if x.prior_anchor else None
        cert=json.loads(x.prior_certificate.read_text())if x.prior_certificate else None
        if a and "anchor" in a:
            if cert is None:cert=a.get("certificate")
            a=a["anchor"]
        out=c.adopt_r3(x.checkpoint,x.r3_db,r,prior_anchor=a,trusted_prior_anchor_sha256=x.trusted_prior_sha,prior_certificate=cert)
        out={"anchor":out["anchor"],"best_metric":out["state"]["best_metric"]}
    elif x.cmd=="recover":out=c.recover_anchor(x.checkpoint,x.anchor)
    elif x.cmd=="audit":out=c.run(x.checkpoint,registry(),max_passes=0)
    elif x.cmd=="export":
        # Lock through verification and exact export; do not dispatch a paused/blocked candidate.
        r=c.run(x.checkpoint,registry(),max_passes=0,trusted_anchor=x.anchor)
        if r["state"]!="converged":raise c.Refusal("export requires converged verified checkpoint")
        with c.locked(x.checkpoint):
            s=c.read_json(x.checkpoint/"state.json")
            if c.state_hash(s)!=x.anchor:raise c.Refusal("checkpoint changed before export")
            best=c.get_circuit(x.checkpoint,r["best_sha256"])
            c.atomic(x.out,c.canonical(best))
        out={"anchor":r["anchor"],"best_sha256":r["best_sha256"],"best_metric":r["best_metric"],"exported":True}
    else:out=c.run(x.checkpoint,registry(),selector=make_selector() if x.adaptive else None,max_passes=x.passes,trusted_anchor=x.anchor)
    print(json.dumps(out,indent=2))
if __name__=="__main__":main()
