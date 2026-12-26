"""Independent receipt replay and a separate, fixed confirmation panel."""
import argparse, gzip, hashlib, json, statistics, sys
from pathlib import Path
from axiom_loop.core import Ledger,FrozenHoldout,IntegrityError,digest
from scripts.cross_verified_study import check_manifest,ROOT,recipe_compare,circuit_compare

def run(gtc,science,run_dir,out):
    check_manifest({"gtc":gtc,"science":science,"loop":ROOT})
    sys.path[:0]=[str(gtc/"src"),str(gtc/"benchmarks"),str(science)]
    import torch
    import stem_independent_panel as ind
    import stem_theorem_search as t
    import stem_cost_ranker as c
    import stem_forward_routing_benchmark as benchmark
    import stem_learned_case_focusing as focusing
    import stem_selective_proof_routing as routing
    import stem_fast_proof_execution as exact
    import stem_structural_stress as stress
    import stem_verified_memory as memory
    import stem_bounded_weight_repair as br
    from axiom_loop.quantum.verified_resource_portfolio import verify_local_candidate
    from axiom_loop.quantum.resource_portfolio import _cost,_counts
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    report=json.loads((run_dir/"report.json").read_text());ledger=Ledger(run_dir/"ledger.jsonl")
    if ledger.verify()!=report["ledger_head"]:raise IntegrityError("receipt ledger head mismatch")
    records=ledger.records();decisions=[r["payload"] for r in records if r["kind"]=="research_decision"]
    if any(r["kind"]=="promote" for r in records):raise IntegrityError("unexpected promotion")
    raw=json.loads((run_dir/"proof-panels.json").read_text())
    panels={k:[{**r,"formula":ind.tuple_tree(r["formula"])} for r in rows] for k,rows in raw.items()}
    terms={};verified={"proof_declarations":0,"countermodels":0,"basis_assignments":0,"circuit_candidates":0};di=0
    known=set()
    for episode in report["rounds"]:
        step=episode["round"]
        for domain,d in episode["decisions"].items():
            rec=decisions[di];di+=1
            if rec["domain"]!=domain or rec["base_digest"]!=digest(d["base"]) or rec["candidate_digest"]!=digest(d["candidate_result"]):raise IntegrityError("ledger receipt digest mismatch")
            gate=recipe_compare(d["base"],d["candidate_result"]) if domain=="proof" else circuit_compare(d["base"],d["candidate_result"])
            if gate!=d["gate"]:raise IntegrityError("decision recomputation mismatch")
            if domain=="proof":
                tasks=panels[str(step)];keys={c.canonical_state((),r["formula"]) for r in tasks}
                if keys&known:raise IntegrityError("overlapping pilot holdouts")
                known|=keys
                # JSON and tuple equivalent canonical encodings, seal unchanged.
                sealed=FrozenHoldout.freeze(domain,raw[str(step)],lambda row:c.canonical_state((),ind.tuple_tree(row["formula"])))
                if sealed.seal!=d["holdout_seal"]:raise IntegrityError("proof panel seal mismatch")
                for arm in ("base","candidate_result"):
                    ps=[]
                    for row,task in zip(d[arm]["rows"],tasks,strict=True):
                        g=task["formula"];p=None if row["proof"] is None else ind.tuple_tree(row["proof"])
                        if row["key"]!=c.canonical_state((),g):raise IntegrityError("wrong proof root")
                        if p is not None:
                            if not task["expected"] or not ind.check_proof(g,p):raise IntegrityError("invalid returned proof")
                            ps.append((g,p));verified["proof_declarations"]+=1
                        elif not task["expected"]:
                            if not ind.verify_model(g,task["countermodel"]):raise IntegrityError("invalid negative witness")
                            verified["countermodels"]+=1
                    terms[f"round_{step}_{arm}"]={"heldout":ps}
            else:
                originals=[x["original"] for x in d["base"]["rows"]]
                if FrozenHoldout.freeze(domain,originals,lambda row:digest({k:row[k] for k in ("n","rows","gates")})).seal!=d["holdout_seal"]:raise IntegrityError("circuit panel seal mismatch")
                for arm in ("base","candidate_result"):
                    for row in d[arm]["rows"]:
                        task=row["original"];n=task["n"];src=tuple((a,tuple(b),c0,d0) for a,b,c0,d0 in task["gates"]);candidate=row["candidate"]
                        result=verify_local_candidate(n,task["rows"],src,candidate)
                        if result["basis_assignments"]!=row["basis_assignments"]:raise IntegrityError("incorrect basis count")
                        cost=_cost(_counts(candidate["encode"],n)+_counts(candidate["operations"],candidate["width"])+_counts(candidate["decode"],n))
                        if {**cost,"local_width":candidate["width"]}!=row["cost"]:raise IntegrityError("counterfeit circuit resource claims")
                        verified["basis_assignments"]+=result["basis_assignments"];verified["circuit_candidates"]+=1
    # Fresh independent timing confirmation, not further policy selection.
    mem=memory.VerifiedMemory.load(gtc/"benchmarks/data/stem-verified-memory.json")
    idx=exact.IndexedMemory(mem);models={}
    for role in ("hybrid","classical"):
        model,_=br.load(role,261264);models[role]=exact.n.NativeRanker(model,role)
    known|=stress.prior_keys(t.dataset(),mem)
    for name in ("structural-stress","fast-proof-fresh","forward-routing","case-focusing","cost-aware"):
        known|={c.canonical_state((),r["formula"]) for r in routing.load(gtc/f"benchmarks/data/stem-{name}-panel.json.gz")}
    fresh=benchmark.new_panel(known,261321)
    out.mkdir(parents=True,exist_ok=True)
    (out/"confirmation-panel.json").write_text(json.dumps(fresh,indent=2)+"\n")
    routes=("forward_then_classical","forward_then_hybrid");timing={k:[] for k in routes}
    for rep in range(5):
        for role in (routes if rep%2==0 else routes[::-1]):
            ps=[];r=focusing.evaluate(fresh,role,128,models,idx,ps if rep==0 else None)
            timing[role].append(r)
            if rep==0:terms[f"confirmation_{role}"]={"heldout":ps}
    summary={k:{"proved":v[0]["proved"],"nodes":v[0]["nodes"],"quantum_rows":v[0]["quantum_rows"],"median_seconds":statistics.median(x["seconds"] for x in v),"runs":v} for k,v in timing.items()}
    counts=t.export_lean(terms,out/"cross-verified-proofs.lean")
    result={"ledger_head":ledger.head,"replayed":verified,"confirmation_panel_sha256":hashlib.sha256((out/"confirmation-panel.json").read_bytes()).hexdigest(),"confirmation":summary,"lean_declarations":counts,"production_promotion":False}
    (out/"audit.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({**{k:v for k,v in result.items() if k!="confirmation"},"confirmation":{k:{a:b for a,b in v.items() if a!="runs"} for k,v in summary.items()}},indent=2),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--gtc",required=True,type=Path);p.add_argument("--science",required=True,type=Path);p.add_argument("--run",required=True,type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    run(a.gtc.resolve(),a.science.resolve(),a.run.resolve(),a.out.resolve())
