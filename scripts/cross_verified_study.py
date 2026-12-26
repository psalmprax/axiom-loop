"""Pinned GTC proof engine and AXIOM-Q compiler portfolio on one LOOP review ledger."""
from __future__ import annotations
import argparse, gzip, hashlib, json, os, random, statistics, sys, time
from pathlib import Path
from axiom_loop.core import Ledger,FilePin,IntegrityError,digest,file_digest
from axiom_loop.research.cross_verified_workflow import Domain,run_review

ROOT=Path(__file__).resolve().parents[1]
PIN_FILE=ROOT/"docs/cross-verified-pins.json"

def check_manifest(roots):
    pins=json.loads(PIN_FILE.read_text())
    for name,item in pins.items():
        root=roots[name].resolve()
        for rel,want in item["files"].items():
            f=(root/rel).resolve()
            if not f.is_relative_to(root) or not f.is_file() or file_digest(f)!=want:raise IntegrityError(f"{name}: pinned file mismatch: {rel}")
    return pins

def recipe_compare(base,cand):
    # No previously verified mathematical proof may be lost. Node and time
    # accounting are distinct: this gate targets elapsed CPU cost at fixed cap.
    rows=zip(base["rows"],cand["rows"],strict=True)
    lost=0;added=0
    for b,a in rows:
        if b["key"]!=a["key"]:raise IntegrityError("unpaired proof tasks")
        lost+=int(b["proved"] and not a["proved"]);added+=int(a["proved"] and not b["proved"])
    improved=cand["median_seconds"]<=.9*base["median_seconds"]
    # Proof quality first: admit a strict improvement in coverage or >=10%
    # measured speedup with no forgetting and identical proof budget.
    return {"eligible":lost==0 and (added>0 or improved),"lost":lost,"added":added,"speedup":base["median_seconds"]/max(cand["median_seconds"],1e-12),"rank":[-cand["proved"],cand["median_seconds"],cand["nodes"]]}

def circuit_compare(base,cand):
    wins=0;regressed=0
    for b,a in zip(base["rows"],cand["rows"],strict=True):
        if b["key"]!=a["key"]:raise IntegrityError("unpaired circuit tasks")
        x=b["cost"];y=a["cost"]
        regressed+=int(any(y[k]>x[k] for k in ("operations","toffoli_like","local_width")))
        wins+=int(any(y[k]<x[k] for k in ("operations","toffoli_like","local_width")))
    return {"eligible":regressed==0 and wins>0,"regressed":regressed,"improved_cases":wins,"rank":[cand["toffoli_like"],cand["operations"],cand["local_width"],cand["seconds"]]}

def execute(gtc,science,out):
    roots={"gtc":gtc,"science":science,"loop":ROOT}
    pins=check_manifest(roots)
    # Pin new coordinator and this adapter in the run before importing other
    # project modules. External files are matched to committed source digests.
    runpin=FilePin.create("review implementation",ROOT,("scripts/cross_verified_study.py","axiom_loop/research/cross_verified_workflow.py","docs/cross-verified-pins.json"))
    def check():check_manifest(roots);runpin.check()
    sys.path[:0]=[str(gtc/"src"),str(gtc/"benchmarks"),str(science)]
    import torch
    import stem_forward_routing_benchmark as benchmark
    import stem_learned_case_focusing as focusing
    import stem_selective_proof_routing as routing
    import stem_fast_proof_execution as exact
    import stem_structural_stress as stress
    import stem_verified_memory as memory
    import stem_independent_panel as ind
    import stem_bounded_weight_repair as br
    import stem_theorem_search as t
    import stem_cost_ranker as c
    from axiom_gtc.affine_quotient import compile_affine_window
    from axiom_gtc.fixed_affine_quotient import compile_fixed_affine
    from axiom_gtc.adaptive_affine_quotient import compile_adaptive_affine
    from apedp_dyn.affine_quotient_certificate import verify_affine_window
    from apedp_dyn.fixed_affine_certificate import verify_fixed_affine
    from apedp_dyn.adaptive_affine_certificate import verify_adaptive_affine
    from axiom_loop.quantum.verified_resource_portfolio import evaluate_verified_portfolio,verify_local_candidate,cancel_commuting_involutions
    from axiom_loop.quantum.resource_portfolio import _cost,_counts
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    mem=memory.VerifiedMemory.load(gtc/"benchmarks/data/stem-verified-memory.json")
    idx=exact.IndexedMemory(mem);models={}
    for role in ("hybrid","classical"):
        model,_=br.load(role,261264);models[role]=exact.n.NativeRanker(model,role)
    known=stress.prior_keys(t.dataset(),mem)
    prior=[]
    for name in ("structural-stress","fast-proof-fresh","forward-routing","case-focusing","cost-aware"):
        prior+=routing.load(gtc/f"benchmarks/data/stem-{name}-panel.json.gz")
    known|={c.canonical_state((),r["formula"]) for r in prior}
    def proof_key(task):return c.canonical_state((),task["formula"])
    # The latest previously published cost-aware evaluation is development only.
    proof_dev=routing.load(gtc/"benchmarks/data/stem-cost-aware-panel.json.gz")
    proof_tasks={}
    def proof_eval(recipe,rows):
        # Actual GTC opt-in engine, not a score proxy. Warm model/init excluded;
        # identical fixed cap and independent final proof checker.
        runs=[focusing.evaluate(rows,recipe,128,models,idx) for _ in range(3)]
        invariant=lambda r:[(x["id"],x["proved"],x["nodes"]) for x in r["rows"]]
        if any(invariant(r)!=invariant(runs[0]) for r in runs):raise IntegrityError("nondeterministic proof verdict")
        terms=[];rowsout=[]
        for task,x in zip(rows,runs[0]["rows"],strict=True):
            p,n,lc,qr=focusing.solve(task["formula"],recipe,128,models,idx)
            if (p is not None)!=x["proved"] or n!=x["nodes"]:raise IntegrityError("proof replay mismatch")
            if p is not None:
                if not task["expected"] or not ind.check_proof(task["formula"],p):raise IntegrityError("invalid proof")
                terms.append((task["formula"],p))
            elif not task["expected"] and not ind.verify_model(task["formula"],task["countermodel"]):raise IntegrityError("invalid refutation witness")
            rowsout.append({"key":proof_key(task),"proved":p is not None,"nodes":n,"quantum_rows":qr,"proof":p})
        return {"proved":sum(z["proved"] for z in rowsout),"nodes":sum(z["nodes"] for z in rowsout),"median_seconds":statistics.median(r["seconds"] for r in runs),"runs_seconds":[r["seconds"] for r in runs],"rows":rowsout}
    routes={"dynamic":(compile_affine_window,verify_affine_window),"fixed":(compile_fixed_affine,verify_fixed_affine),"adaptive":(compile_adaptive_affine,verify_adaptive_affine)}
    def identity(n,gates):return dict(width=n,encode=(),operations=gates,decode=(),input_physical_to_original=tuple(range(n)),output_physical_to_original=tuple(range(n)))
    def quantum_tasks(seed,number=80):
        rng=random.Random(seed);out=[]
        for j in range(number):
            n=rng.randrange(2,8);piv=rng.sample(range(n),rng.randrange(n));free=[q for q in range(n) if q not in piv]
            rows=tuple((1<<p)|sum(1<<q for q in free if rng.randrange(2))|(rng.randrange(2)<<n) for p in piv)
            gates=[]
            for _ in range(rng.randrange(5,20)):
                op,k=rng.choice([("X",1),("CX",2),("SWAP",2),("CCX",3),("NEG",0),("Z",1),("CZ",2),("CCZ",3)])
                if k<=n:gates.append((op,tuple(rng.sample(range(n),k)),None,None))
            # Balanced control: half raw random windows; half deliberately
            # contain a repeated self-inverse gate with an intervening operation.
            if j%2==1 and gates:
                g=rng.choice(gates);pos=rng.randrange(len(gates)+1);gates[pos:pos]=[g,g]
            out.append({"n":n,"rows":rows,"gates":tuple(gates),"planted_repetition":bool(j%2)})
        return out
    def qkey(task):return digest({k:task[k] for k in ("n","rows","gates")})
    def portfolio(task,recipe):
        n,rows,source=task["n"],task["rows"],task["gates"];saved={}
        def wrap(name,compiler,checker,pre):
            def compile_(n,rows,src):
                original=cancel_commuting_involutions(src,n) if pre else src
                if pre:verify_local_candidate(n,rows,src,identity(n,original))
                candidate=compiler(n,rows,original);saved[name]=candidate
                return candidate
            def check_(n,rows,src,candidate):
                original=cancel_commuting_involutions(src,n) if pre else src
                # Existing APEDP certificate and independent AXIOM-Q basis/phase
                # replay remain mandatory for every emitted candidate.
                return checker(n,rows,original,candidate)
            return compile_,check_
        registered={k:wrap(k,f,v,False) for k,(f,v) in routes.items()}
        if recipe=="pre_cancel_union":
            registered.update({"pre_"+k:wrap("pre_"+k,f,v,True) for k,(f,v) in routes.items()})
        res=evaluate_verified_portfolio(n,rows,source,registered)
        def materialize(name):
            if name=="source":return identity(n,source)
            if name=="commuting_cancel":return identity(n,cancel_commuting_involutions(source,n))
            if name.endswith("+cancel"):
                out=dict(saved[name[:-7]])
                for k,width in (("encode",n),("operations",out["width"]),("decode",n)):out[k]=cancel_commuting_involutions(out[k],width)
                return out
            return saved[name]
        # Never trade a resource regression for a different local gain.
        # The old verified portfolio selection remains eligible in the union.
        if recipe=="pre_cancel_union":
            base_names={"source","commuting_cancel","dynamic","fixed","adaptive","dynamic+cancel","fixed+cancel","adaptive+cancel"}
            base_result=evaluate_verified_portfolio(n,rows,source,{k:v for k,v in registered.items() if k in base_names})
            base_cost={**base_result["selected_cost"],"local_width":base_result["selected_local_width"]}
            choices=[z for z in res["candidates"] if z["total"]["operations"]<=base_cost["operations"] and z["total"]["toffoli_like"]<=base_cost["toffoli_like"] and z["local_width"]<=base_cost["local_width"]]
            selected=min(choices,key=lambda z:(z["total"]["toffoli_like"],z["total"]["operations"],z["local_width"],z["route"]),default=None)
            chosen=selected["route"] if selected is not None else base_result["selected"]
        else:chosen=res["selected"]
        candidate=materialize(chosen);proof=verify_local_candidate(n,rows,source,candidate)
        cost=_cost(_counts(candidate["encode"],n)+_counts(candidate["operations"],candidate["width"])+_counts(candidate["decode"],n))
        return {"key":qkey(task),"route":chosen,"cost":{**cost,"local_width":candidate["width"]},"basis_assignments":proof["basis_assignments"],"candidate":candidate,"original":task,"verified":True,"competition_promotion":False}
    def quantum_eval(recipe,rows):
        start=time.perf_counter();out=[portfolio(task,recipe) for task in rows]
        return {"operations":sum(z["cost"]["operations"] for z in out),"toffoli_like":sum(z["cost"]["toffoli_like"] for z in out),"local_width":sum(z["cost"]["local_width"] for z in out),"basis_assignments":sum(z["basis_assignments"] for z in out),"seconds":time.perf_counter()-start,"rows":out}
    def fresh(name,step,seen):
        if name=="proof":
            result=benchmark.new_panel(known|seen,261319+step);known.update(proof_key(r) for r in result);proof_tasks[str(step+1)]=result;return result
        return quantum_tasks(261340+step)
    domains=(Domain("proof",("forward_then_classical","forward_heuristic","forward_then_hybrid","forward","hybrid"),"forward_then_classical",proof_eval,recipe_compare,proof_key),
             Domain("circuit",("current_portfolio","pre_cancel_union"),"current_portfolio",quantum_eval,circuit_compare,qkey))
    out.mkdir(parents=True,exist_ok=True)
    ledger=Ledger(out/"ledger.jsonl")
    result=run_review(domains,{"proof":proof_dev,"circuit":quantum_tasks(261339)},fresh,ledger,check,rounds=2,pin_record={"inputs":{k:{"commit":v["commit"],"tree":v["tree"],"manifest_digest":digest(v["files"])} for k,v in pins.items()},"implementation":dict(runpin.files)})
    result["pinned_inputs"]={k:{"commit":v["commit"],"tree":v["tree"],"files":len(v["files"])} for k,v in pins.items()}
    result["implementation_pin"]={k:v for k,v in runpin.files}
    (out/"report.json").write_text(json.dumps(result,indent=2)+"\n")
    (out/"proof-panels.json").write_text(json.dumps(proof_tasks,indent=2)+"\n")
    print(json.dumps({"research_incumbents":result["research_incumbents"],"rounds":[{"round":x["round"],"decisions":{k:{"parent":d["parent"],"candidate":d["candidate"],"accepted":d["research_accepted"],"gate":d["gate"]} for k,d in x["decisions"].items()}} for x in result["rounds"]]},indent=2),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--gtc",required=True,type=Path);p.add_argument("--science",required=True,type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    execute(a.gtc.resolve(),a.science.resolve(),a.out.resolve())
