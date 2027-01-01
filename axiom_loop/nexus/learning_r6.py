"""R6 actual frozen hybrid inference: pure structural metadata and contraction paths.

No posterior/session row cache, no model/router/threshold changes. Cache only
AST multiplication-presence metadata and normalized expression/style keys. For
the original fallback tree, precompile NumPy's *same* einsum contraction path
for each batch shape and reuse that path, preserving the original numerical
contraction order. Two independently cold paired rounds compare complete
inference against the R4 runtime default, including common model and kernel
setup. Fresh task signatures are disjoint from all earlier model panels.
"""
from __future__ import annotations
from pathlib import Path
from functools import lru_cache
import argparse,gzip,itertools,json,time
import numpy as np
from . import learning as canonical
from . import learning_r4 as r4
from . import learning_r5 as r5
from . import learning_r5_dense as r5b

SEEDS=(2026123111,2026123112)
FRESH_SHA="94b5fb530410e25f6de4057eab2f797dbe9c7ec903ec91bba4d572a4d411f2d2"
EPS=2e-10
ROUNDS=2
MIN_FRACTIONAL_IMPROVEMENT=0.05

@lru_cache(maxsize=16384)
def contains_mul(e):
    if e[0]in ("v","c"):return False
    return e[0]=="x"or contains_mul(e[1])or contains_mul(e[2])

@lru_cache(maxsize=32768)
def structural_key(e,s):
    return (e,s if contains_mul(e)else "-")

@lru_cache(maxsize=64)
def original_path(batch):
    # No actual model probability values enter path estimation; shapes only.
    a=np.empty((batch,8),np.float64);k=np.empty((8,8,8),np.float64)
    return tuple(np.einsum_path("bi,bj,ijk->bk",a,a,k,optimize=True)[0])

def clear_metadata():
    contains_mul.cache_clear();structural_key.cache_clear();original_path.cache_clear()

def evaluator_classes():
    from engine import Evaluator
    from axiom_gtc.r38_dependency_geometry import OPS
    Counting,Structural=r4.evaluator_classes()
    I=np.eye(8)
    class BaseReference(Counting):
        def __init__(self,x,kmap,memo):super().__init__(x,kmap)
        @property
        def logical_requests(self):return self.external_calls
    class BaseSupplement(Structural):
        def __init__(self,x,kmap,memo):super().__init__(x,kmap)
        @property
        def logical_requests(self):return self.external_calls
        def reference(self,e,s):return Counting.run(self,e,s)
    class FastStructuralMetadata:
        def key(self,e,s):return structural_key(e,s)
        def tree(self,e,s):
            # Literal R9/R4 fallback tree arithmetic, with precomputed identical
            # path only for the two-latent contraction. No probability memoization
            # beyond the per-expression cache already present in R4.
            key=self.key(e,s)
            if key in self.tree_cache:return self.tree_cache[key]
            if e[0]not in OPS:p=I[self.value(e)]
            else:
                k=self.kmap[s][OPS.index(e[0])];a,b=e[1:];l=self.tree(a,s);r=self.tree(b,s)
                if a[0]not in OPS:p=np.einsum("bi,bik->bk",r,k[self.value(a)])
                elif b[0]not in OPS:p=np.einsum("bi,bik->bk",l,k[:,self.value(b),:].transpose(1,0,2))
                else:p=np.einsum("bi,bj,ijk->bk",l,r,k,optimize=list(original_path(self.n)))
                self.tree_ops+=1
            self.tree_cache[key]=p
            return p
    class FastReference(FastStructuralMetadata,Counting):
        def __init__(self,x,kmap,memo):super().__init__(x,kmap)
        @property
        def logical_requests(self):return self.external_calls
    class FastSupplement(FastStructuralMetadata,Structural):
        def __init__(self,x,kmap,memo):super().__init__(x,kmap)
        @property
        def logical_requests(self):return self.external_calls
        def reference(self,e,s):return Counting.run(self,e,s)
    return (BaseReference,BaseSupplement),(FastReference,FastSupplement)

def panel(base):
    from fresh import generate,sig
    d=json.load(gzip.open(base/"shtuka-r7/llm/development-and-frozen-receipt.json.gz"))
    h=json.load(gzip.open(base/"shtuka-r7/llm/heldout-receipt.json.gz"))
    old=d["train"]+d["calibration"]+h["test"]+h["stress"]
    for name in ("shtuka-r10","shtuka-r11","shtuka-r12"):old+=json.loads((base/name/"llm/fresh-panel.json").read_bytes())
    # Earlier fresh fixtures used only as signature exclusions, not outcomes.
    old+=r4.make_panel(base)+r5.make_panel(base)+r5b.panel(base)
    out=[]
    for seed in SEEDS:
        z=generate(old+out,seed=seed)
        if {sig(c)for c in z}&{sig(c)for c in old+out}:raise RuntimeError("fresh signature leakage")
        out+=z
    return out

def execute_panel(cases,k,planner,armfit,early,fast):
    from latent_representation import compile_mul
    from engine import compile_graph
    # Include cold compiler/cache setup and actual arithmetic-kernel compilation
    # in the measured interval. Both alternatives receive the same input kernel.
    start=time.perf_counter_ns()
    compile_graph.cache_clear();clear_metadata()
    classes=evaluator_classes()[int(fast)]
    by=compile_mul(k)
    setup=time.perf_counter_ns()-start
    outputs=[]
    for c in cases:outputs.append(r5.memo_select_and_run(c,planner,by,armfit,early,classes,None))
    elapsed=time.perf_counter_ns()-start
    return outputs,{"elapsed_ns":elapsed,"setup_ns":setup,"inference_ns":elapsed-setup,
                    "key_cache":structural_key.cache_info()._asdict(),"mul_cache":contains_mul.cache_info()._asdict(),
                    "path_cache":original_path.cache_info()._asdict(),
                    "compile_graph_cache":compile_graph.cache_info()._asdict()}

def compare_round(cases,a,b):
    from fresh import labels
    records=[]
    total={"words":0,"baseline_hits":0,"candidate_hits":0,"baseline_nll":0.,"candidate_nll":0.,
           "argmax_mismatches":0,"route_mismatches":0,"gate_mismatches":0,"anchor_byte_mismatch_cases":0,
           "final_byte_mismatch_cases":0,"max_probability_delta":0.,
           "baseline_calls":0,"candidate_calls":0,"baseline_entries":0,"candidate_entries":0,
           "baseline_elimination_steps":0,"candidate_elimination_steps":0,
           "baseline_fallback_tree_ops":0,"candidate_fallback_tree_ops":0,"work_mismatch_cases":0}
    cost_keys=("calls","abstract_entries","elimination_steps","fallback_tree_ops","structural_cuts")
    for j,(c,x,z)in enumerate(zip(cases,a,b)):
        y=labels(c,np.asarray(c["heldout"]));delta=max(float(np.max(abs(x[1]-z[1]))),float(np.max(abs(x[2]-z[2]))))
        total["words"]+=len(y);total["baseline_hits"]+=int(np.sum(x[2].argmax(1)==y));total["candidate_hits"]+=int(np.sum(z[2].argmax(1)==y))
        total["baseline_nll"]+=float(-np.log(np.clip(x[2][np.arange(len(y)),y],1e-12,1)).sum());total["candidate_nll"]+=float(-np.log(np.clip(z[2][np.arange(len(y)),y],1e-12,1)).sum())
        total["max_probability_delta"]=max(total["max_probability_delta"],delta);total["argmax_mismatches"]+=int(np.sum(x[2].argmax(1)!=z[2].argmax(1)))
        total["route_mismatches"]+=int(x[0]!=z[0]);total["gate_mismatches"]+=int(x[3]!=z[3]);total["anchor_byte_mismatch_cases"]+=int(not np.array_equal(x[1],z[1]));total["final_byte_mismatch_cases"]+=int(not np.array_equal(x[2],z[2]))
        total["work_mismatch_cases"]+=int(any(x[4][k]!=z[4][k]for k in cost_keys))
        for tag,w in (("baseline",x),("candidate",z)):
            for name,key in (("calls","calls"),("entries","abstract_entries"),("elimination_steps","elimination_steps"),("fallback_tree_ops","fallback_tree_ops")):total[tag+"_"+name]+=w[4][key]
        records.append({"case":j,"route":x[0],"candidate_route":z[0],"gate":bool(x[3]),"candidate_gate":bool(z[3]),"truth":y.tolist(),
                        "baseline_words":x[2].argmax(1).tolist(),"candidate_words":z[2].argmax(1).tolist(),
                        "baseline_anchor_sha256":r4.sha(x[1].astype("<f8").tobytes()),"candidate_anchor_sha256":r4.sha(z[1].astype("<f8").tobytes()),
                        "baseline_posterior_sha256":r4.sha(x[2].astype("<f8").tobytes()),"candidate_posterior_sha256":r4.sha(z[2].astype("<f8").tobytes()),
                        "probability_delta":canonical.dec(delta),"baseline_work":x[4],"candidate_work":z[4]})
    return {k:canonical.dec(v)if type(v)is float else v for k,v in total.items()},records

def run_study(repos):
    out=Path(repos["study_output"]).resolve()
    if Path(__file__).parent.resolve()in out.parents:raise ValueError("protected output")
    out.mkdir(parents=True,exist_ok=True)
    loop=r4.checkout_root(repos,"r6_learning_loop"if "r6_learning_loop"in repos else "r5_learning_loop"if "r5_learning_loop"in repos else "r4_learning_loop"if "r4_learning_loop"in repos else "axiom-loop")
    gtc=r4.checkout_root(repos,"axiom-gtc");revision=r4.git(gtc,"rev-parse","HEAD").decode().strip()
    inputs=out.parent/(out.name+"-restored-inputs");inputs.mkdir(exist_ok=True)
    t0=time.perf_counter_ns();base,archives=r4.restore(loop,gtc,inputs);archive_setup_ns=time.perf_counter_ns()-t0
    from fresh import labels
    from verify import symbolic
    from latent_representation import compile_mul,tup
    from engine import compile_graph
    from bench import selector
    d=json.load(gzip.open(base/"shtuka-r7/llm/development-and-frozen-receipt.json.gz"));h=json.load(gzip.open(base/"shtuka-r7/llm/heldout-receipt.json.gz"))
    f=json.loads((base/"shtuka-r12/llm/frozen.json").read_bytes());early=json.loads((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())
    if early["r12_fit_sha256"]!=r4.sha((base/"shtuka-r12/llm/frozen.json").read_bytes())or r4.sha((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())!=(base/"shtuka-r12b/llm/early-exit/frozen.sha256").read_text().strip():raise RuntimeError("frozen policy identity")
    cases=panel(base);raw=r4.panel_bytes(cases)
    if r4.sha(raw)!=FRESH_SHA:raise RuntimeError("fresh panel digest "+r4.sha(raw))
    (out/"fresh-panel.json").write_bytes(raw)
    checks=0
    for c in cases:
        x=np.array(list(itertools.product(range(8)if c["kind"]=="gl-poly"else [1,3,5,7],repeat=2)));y=labels(c,x)
        for p in c["plans"]:
            if not np.array_equal(symbolic(tup(p["ast"]),x),y):raise RuntimeError("modular certificate")
            checks+=len(y)
        if np.array_equal(symbolic(("p",tup(c["plans"][0]["ast"]),("c",1)),x),y):raise RuntimeError("bad route passed")
    gen=r4.load_models_local(base,gtc);arms=[];records=[]
    for i in range(22):
        t=time.perf_counter_ns();meta,k,got=next(gen);shared_model_setup=time.perf_counter_ns()-t
        if not meta==d["arms"][i]["identity"]==f["arms"][i]["identity"]==early["arms"][i]["identity"]:raise RuntimeError("weight identity")
        by=compile_mul(k);planner=d["arms"][i]["planner"];compile_graph.cache_clear()
        max_nll=0.
        for c,r in zip(h["test"],h["arms"][i]["test"]["per_task"]):
            a=selector(c,planner,by,True);y=np.asarray(r["true_values"]);nll=float(-np.log(np.clip(a["p"][np.arange(len(y)),y],1e-12,1)).sum())
            max_nll=max(max_nll,abs(nll-r["selected"]["metrics"]["nll_sum"]))
            if a["idx"]!=r["selected_index"]or not np.array_equal(a["p"].argmax(1),r["selected"]["prediction"])or max_nll>EPS:raise RuntimeError("archived model drift")
        # Independent check: original R4 public entrypoint vs measured wrapper.
        check_by=compile_mul(k)
        for c in cases[:2]:
            ref=r4.select_and_run(c,planner,check_by,f["arms"][i],early["arms"][i],r4.evaluator_classes()[1],reuse=True)
            test=r5.memo_select_and_run(c,planner,check_by,f["arms"][i],early["arms"][i],evaluator_classes()[0],None)
            if ref[0]!=test[0]or ref[3]!=test[3]or not np.array_equal(ref[1],test[1])or not np.array_equal(ref[2],test[2]):raise RuntimeError("baseline wrapper drift")
        arm={"identity":meta,"local_kernel_sha256":got,"archived_byte_match":got==meta["kernel_sha256"],"archived_cases_replayed":len(h["test"]),
             "archived_nll_max_delta":canonical.dec(max_nll),"shared_model_setup_ns":shared_model_setup,"rounds":[]}
        previous=None
        for rep in range(ROUNDS):
            first_fast=bool((i+rep)%2)
            if first_fast:
                b,bt=execute_panel(cases,k,planner,f["arms"][i],early["arms"][i],True)
                a,at=execute_panel(cases,k,planner,f["arms"][i],early["arms"][i],False)
            else:
                a,at=execute_panel(cases,k,planner,f["arms"][i],early["arms"][i],False)
                b,bt=execute_panel(cases,k,planner,f["arms"][i],early["arms"][i],True)
            metrics,rows=compare_round(cases,a,b)
            baseline_digest=canonical.digest([x["baseline_posterior_sha256"]for x in rows]);candidate_digest=canonical.digest([x["candidate_posterior_sha256"]for x in rows])
            if previous is not None and (baseline_digest,candidate_digest)!=previous:raise RuntimeError("nonrepeatable posterior")
            previous=(baseline_digest,candidate_digest)
            metrics.update(round=rep,execution_order="candidate-baseline"if first_fast else "baseline-candidate",
                           baseline_timing=at,candidate_timing=bt,baseline_end_to_end_ns=at["elapsed_ns"]+shared_model_setup,
                           candidate_end_to_end_ns=bt["elapsed_ns"]+shared_model_setup,baseline_posterior_digest=baseline_digest,candidate_posterior_digest=candidate_digest)
            arm["rounds"].append(metrics)
            for x in rows:records.append({"arm":i,"round":rep,**x})
        arms.append(arm)
        print("R6 hybrid",i,meta["arm"],arm["rounds"][0]["baseline_hits"],arm["rounds"][0]["candidate_hits"],
              [(round(q["baseline_end_to_end_ns"]/q["candidate_end_to_end_ns"],3),q["route_mismatches"],q["final_byte_mismatch_cases"])for q in arm["rounds"]],flush=True)
    # Unique fresh prediction count uses one round; both round metrics disclosed.
    sumkeys=("words","baseline_hits","candidate_hits","baseline_nll","candidate_nll","argmax_mismatches","route_mismatches","gate_mismatches","anchor_byte_mismatch_cases","final_byte_mismatch_cases","work_mismatch_cases","baseline_calls","candidate_calls","baseline_entries","candidate_entries","baseline_elimination_steps","candidate_elimination_steps","baseline_fallback_tree_ops","candidate_fallback_tree_ops","baseline_end_to_end_ns","candidate_end_to_end_ns")
    rounds=[]
    for rep in range(ROUNDS):
        rr=[a["rounds"][rep]for a in arms]
        z={k:sum(float(q[k])for q in rr)if k.endswith("_nll")else sum(q[k]for q in rr)for k in sumkeys}
        z["max_probability_delta"]=max(float(q["max_probability_delta"])for q in rr)
        z["baseline_inference_ns"]=sum(q["baseline_timing"]["inference_ns"]for q in rr);z["candidate_inference_ns"]=sum(q["candidate_timing"]["inference_ns"]for q in rr)
        z["baseline_setup_ns"]=sum(q["baseline_timing"]["setup_ns"]for q in rr);z["candidate_setup_ns"]=sum(q["candidate_timing"]["setup_ns"]for q in rr)
        z["baseline_full_with_archive_setup_ns"]=z["baseline_end_to_end_ns"]+archive_setup_ns;z["candidate_full_with_archive_setup_ns"]=z["candidate_end_to_end_ns"]+archive_setup_ns
        z["faster_arms"]=sum(q["candidate_end_to_end_ns"]<q["baseline_end_to_end_ns"]for q in rr)
        z["round"]=rep;rounds.append(z)
    passed=bool(len(arms)==22 and all(q["argmax_mismatches"]==q["route_mismatches"]==q["gate_mismatches"]==q["anchor_byte_mismatch_cases"]==q["final_byte_mismatch_cases"]==q["work_mismatch_cases"]==0 and q["max_probability_delta"]==0 for q in rounds))
    # Conservative default recommendation: two cold, order-balanced measured
    # runs, common setup charged, >=5% improvement including model + archive
    # setup, and at least 16/22 model arm records faster in each.
    runtime_win=bool(passed and all(q["candidate_full_with_archive_setup_ns"]<=(1-MIN_FRACTIONAL_IMPROVEMENT)*q["baseline_full_with_archive_setup_ns"]and q["faster_arms"]>=16 for q in rounds))
    # Distinct model-class comparison, same frozen arms and actual route policy.
    groups=r5.metric_group([{**a["rounds"][0],"identity":a["identity"]}for a in arms])
    sources=[{"repository":"psalmprax/axiom-gtc","revision":revision,"path":p,"sha256":r4.verify_source(gtc,revision,p)}for p in ["src/axiom_gtc/analytic_transformer_r33.py","src/axiom_gtc/r40_proof_gradient.py","scripts/benchmark_r37_stem_composition.py","scripts/benchmark_r37_stem_learned_composition.py","scripts/benchmark_direction7_causal_stem.py","src/axiom_gtc/r38_dependency_geometry.py"]]
    result={"passed":passed,"scoped_runtime_candidate":runtime_win,"automatic_promotion":False,"runtime_gate":"Two order-balanced cold rounds, exact byte-identical route/gate/posteriors and work counts, at least 5% end-to-end including common setup and 16/22 model arm records faster in each",
            "scope":"Actual 22 frozen hybrid arithmetic model arms; pure structural metadata and original-path compilation versus R4 runtime default; no posterior memo, retraining, physical advantage or general language claim",
            "sources":sources,"historical_source_revision":r4.GTC_PIN,"executed_source_revision":revision,"archive_sources":archives,
            "fresh_fixture_sha256":FRESH_SHA,"fresh_tasks":len(cases),"full_grid_certificate_checks":checks,"exact_weight_records":len(arms),
            "unique_weight_count":len({a["identity"]["weight_sha256"]for a in arms}),"exact_archived_kernel_hash_matches":sum(a["archived_byte_match"]for a in arms),
            "archived_numeric_replay_cases":sum(a["archived_cases_replayed"]for a in arms),"max_archived_nll_delta":canonical.dec(max(float(a["archived_nll_max_delta"])for a in arms)),
            "independent_r4_entrypoint_cases":len(arms)*2,"cold_rounds":ROUNDS,"unique_fresh_words":rounds[0]["words"],"total_repeated_words":sum(q["words"]for q in rounds),
            "archive_restore_ns":archive_setup_ns,"all_actual_model_arms":arms,"round_totals":[{k:canonical.dec(v)if type(v)is float else v for k,v in q.items()}for q in rounds],
            "matched_arm_groups":groups,"learned_weights_changed":False,"universal_superiority_established":False}
    result["records_sha256"]=canonical.write(out,"records.json",records);canonical.write(out,"study.json",result);return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--loop",type=Path,required=True);p.add_argument("--gtc",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    res=run_study({"r6_learning_loop":str(a.loop),"axiom-gtc":str(a.gtc),"study_output":str(a.out)})
    print(json.dumps({k:v for k,v in res.items()if k!="all_actual_model_arms"},indent=2))
    if not res["passed"]:raise SystemExit(1)
