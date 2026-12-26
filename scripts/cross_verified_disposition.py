"""Conservative final research disposition; no promotion or deployment."""
import argparse,json,time
from pathlib import Path
import sys
from scripts.cross_verified_study import ROOT,check_manifest

def run(gtc,science,run_path,audit_path):
    check_manifest({"gtc":gtc,"science":science,"loop":ROOT})
    sys.path[:0]=[str(gtc/"src"),str(science)]
    from axiom_gtc.affine_quotient import compile_affine_window
    from axiom_gtc.fixed_affine_quotient import compile_fixed_affine
    from axiom_gtc.adaptive_affine_quotient import compile_adaptive_affine
    from apedp_dyn.affine_quotient_certificate import verify_affine_window
    from apedp_dyn.fixed_affine_certificate import verify_fixed_affine
    from apedp_dyn.adaptive_affine_certificate import verify_adaptive_affine
    from axiom_loop.quantum.verified_resource_portfolio import evaluate_verified_portfolio
    routes={"dynamic":(compile_affine_window,verify_affine_window),"fixed":(compile_fixed_affine,verify_fixed_affine),"adaptive":(compile_adaptive_affine,verify_adaptive_affine)}
    r=json.loads(run_path.read_text());a=json.loads(audit_path.read_text())
    old=a["confirmation"]["forward_then_classical"];new=a["confirmation"]["forward_then_hybrid"]
    matched=all(x["id"]==y["id"] and (not x["proved"] or y["proved"]) for x,y in zip(old["runs"][0]["rows"],new["runs"][0]["rows"],strict=True))
    proof_support=matched and new["median_seconds"]<=.9*old["median_seconds"]
    # Independent old portfolio comparison against the second untouched circuit
    # panel already used for exact semantic replay, not used to select Q recipe.
    rows=r["rounds"][1]["decisions"]["circuit"]["base"]["rows"];before=[];after=[];wins=reg=0;start=time.perf_counter()
    for row in rows:
        t=row["original"];src=tuple((a,tuple(b),c,d) for a,b,c,d in t["gates"])
        v=evaluate_verified_portfolio(t["n"],t["rows"],src,routes)
        x={**v["selected_cost"],"local_width":v["selected_local_width"]};y=row["cost"]
        wins+=int(any(y[k]<x[k] for k in ("operations","toffoli_like","local_width")))
        reg+=int(any(y[k]>x[k] for k in ("operations","toffoli_like","local_width")))
        before.append(x);after.append(y)
    circuit={"cases":len(rows),"improved_cases":wins,"regressing_cases":reg,"prior":{k:sum(v[k] for v in before) for k in ("operations","toffoli_like","local_width")},"pre_cancel_union":{k:sum(v[k] for v in after) for k in ("operations","toffoli_like","local_width")},"old_portfolio_replay_seconds":time.perf_counter()-start}
    return {"proof_confirmation":{"eligible":proof_support,"retained_research_recipe":"forward_then_hybrid" if proof_support else "forward_then_classical","baseline_median_seconds":old["median_seconds"],"candidate_median_seconds":new["median_seconds"],"no_forgotten":matched},"circuit_confirmation":circuit,"circuit_research_recipe":"pre_cancel_union" if reg==0 and wins>0 else "current_portfolio","production_promotion":False,"note":"Offline confirmation; no changes to project defaults, competition candidate or release ledger."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--gtc",required=True,type=Path);p.add_argument("--science",required=True,type=Path);p.add_argument("--run",required=True,type=Path);p.add_argument("--audit",required=True,type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=run(a.gtc.resolve(),a.science.resolve(),a.run,a.audit);a.out.write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
