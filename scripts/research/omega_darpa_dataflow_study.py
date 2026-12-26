"""Patent-inspired resource sharing on actual R6/R7 DQI tensor interfaces.

Original algorithms, not replicas of patent claims. Tests full arbitrary-input
ANF on actual source blocks in the existing exact splicer before integration.
"""
import argparse,json,sys,time,collections,hashlib
from pathlib import Path
from axiom_gtc.omega_actual_tower import recover_terms
from axiom_gtc.omega_trace_projection import projection,compile_accumulator,scalar_phase,compile_phase,rebase
from axiom_gtc.omega_dataflow_frames import compile_shared,compile_bilinear_phase
from scientia_x.omega_field_isotopy import discover
from scientia_x.omega_trace_discovery import discover_projection
from apedp_dyn.omega_field_isotopy_certificate import verify,verify_terms
from apedp_dyn.omega_trace_certificate import verify_compiled
from axiom_loop.research.omega_budgeted_selection import evaluate
from axiom_loop.research.omega_exact_portfolio import choose

def run(root,models_path,trace_path,out):
    sys.path.insert(0,str(root/'r7'))
    from bilinear_frame import synth
    models=json.loads(models_path.read_text())
    matches={r["start"]:r["natural_matches"] for r in json.loads(trace_path.read_text())["rows"]}
    parent=json.loads((root/'r7'/'dqi-affine-frame.json').read_text())["regions"]
    ps={r["start"]:r for r in parent};outrows=[];receipts=[];phase=[];projs=[];t=time.monotonic()
    arm_names=("original","greedy","near","reverse")
    for x in models:
        m=x["model"];T=m["tensor"];n=m["degree"];tail=x["tail"];s=x["start"];e=x["end"]
        c=discover(T);verify(T,c);terms=recover_terms(c);verify_terms(T,terms)
        # Reproduce R6 tower arm and evaluate independently certified new variants.
        old=synth(terms,m,4813,lookahead=4,policy="greedy")+tail
        best=old;name="r6";costs={"r6":len(old)}
        for policy in arm_names:
            g=compile_shared(n,n,terms,policy=policy,seed=4813)
            proof=verify_compiled(T,[1<<i for i in range(n)],g)
            if proof["counts"]["CCX"]!=len(terms):raise ValueError("nonlinear cost")
            qs=m["a"]+m["b"]+m["t"]
            new=[(33 if op=="CX" else 49,[qs[j] for j in q]) for op,*q in g]+tail
            costs[policy]=len(new)
            if len(new)<len(best):best=new;name=policy
        source=ps[s]
        outrows.append({"start":s,"end":e,"source_ops":e-s,"source_costed":source["source_ccx"],"replacement":best})
        receipts.append({"id":s,"tensor_key":hashlib.sha256(json.dumps(T,separators=(",",":")).encode()).hexdigest(),"group":str(n),"degree":n,"costs":costs,"selected":name,"source_ops":e-s})
        # Phase-only contract: compare exact R7 independent parity network.
        r,p=scalar_phase(c);base=compile_phase(n,p);opt=compile_bilinear_phase(T,r)
        cert=verify_compiled(T,[r],opt,phase=True)
        phase.append({"id":s,"degree":n,"baseline_ops":len(base),"new_ops":len(opt),"proof":cert})
        # Re-evaluate one actual natural half-register per matching block.
        if matches[s]:
            d=matches[s][0];rows=d["rows"];q=discover_projection(c,rows)
            P,C=projection(c,n//2,q["beta"]);C=rebase(P,C,rows)
            base=compile_accumulator(n,n//2,C)
            candidates=[compile_shared(n,n//2,C,policy=a,seed=4813) for a in arm_names]
            w=min(candidates,key=len);cert=verify_compiled(T,rows,w)
            projs.append({"id":s,"degree":n,"baseline_ops":len(base),"new_ops":len(w),"proof":cert})
        if len(receipts)%40==0:print("actual regions",len(receipts),"elapsed",round(time.monotonic()-t,1),flush=True)
    portfolio=choose(parent,outrows)
    reproduced_r6=sum(max(0,ps[r["id"]]["source_ops"]-min(r["costs"]["r6"],ps[r["id"]].get("resynth_ops",ps[r["id"]]["source_ops"]) if ps[r["id"]].get("accepted") else ps[r["id"]]["source_ops"])) for r in receipts)
    summary={"status":"ACTUAL_SOURCE_SAME_INTERFACE_PORTFOLIO_PRE_SPLICE","regions":len(receipts),
        "all_arm_counts":dict(collections.Counter(r["selected"] for r in receipts)),
        "r6_hybrid_ops_saved":reproduced_r6,"incremental_ops_saved_vs_r6":portfolio["static_ops_saved"]-reproduced_r6,"new_portfolio_ops_saved":portfolio["static_ops_saved"],"new_portfolio_costed_saved":portfolio["toffoli_saved"],"new_portfolio_regions":len(portfolio["regions"]),
        "phase_blocks":len(phase),"phase_baseline_ops":sum(r["baseline_ops"] for r in phase),"phase_new_ops":sum(r["new_ops"] for r in phase),
        "projected_blocks":len(projs),"projected_baseline_ops":sum(r["baseline_ops"] for r in projs),"projected_new_ops":sum(r["new_ops"] for r in projs),
        "resource_selection":evaluate(receipts,2),"elapsed_seconds":time.monotonic()-t,"full_rows":receipts,"phase_rows":phase,"projected_rows":projs,
        "competition_promotion":False}
    out.write_text(json.dumps(summary,separators=(',',':'))+'\n')
    out.with_suffix('.manifest.json').write_text(json.dumps(portfolio,separators=(',',':'))+'\n')
    print({k:v for k,v in summary.items() if not k.endswith("rows")},flush=True)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("root",type=Path);a.add_argument("models",type=Path);a.add_argument("trace",type=Path);a.add_argument("output",type=Path)
    p=a.parse_args();run(p.root.resolve(),p.models,p.trace,p.output)
