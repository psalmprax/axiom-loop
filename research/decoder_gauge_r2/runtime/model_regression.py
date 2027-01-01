"""Actual frozen 22-arm regression: incompatible CCX kernels must not enter model."""
from pathlib import Path
import argparse, gzip, hashlib, json, os, sys
import numpy as np
from model_capability import MODEL, GF4096, R1_BANK, dispatch_capability

def compile_with_admission(k, offer, compile_mul):
    # This boundary intentionally allows no executable offer without a
    # source-bound proof for the model's stochastic operator semantics.
    if k.shape!=(6,8,8,8) or k.dtype!=np.float64 or not np.isfinite(k).all() or np.min(k)<0 or np.max(abs(k.sum(-1)-1))>2e-10:
        raise ValueError("invalid frozen model kernel")
    receipt=dispatch_capability(MODEL,offer)
    if receipt["candidate_admitted"]:raise RuntimeError("no coherent-to-stochastic proof scheme")
    return compile_mul(k.copy()),receipt

def run_study(repos):
    loop=Path(repos["loop"]).resolve();gtc=Path(repos["gtc"]).resolve();out=Path(repos["study_output"]).resolve()
    out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(loop))
    from axiom_loop.nexus import learning_r4 as r4,learning_r5 as r5,learning_r6 as r6
    inputs=out.parent/"model-pinned-inputs";inputs.mkdir(exist_ok=True)
    base,archives=r4.restore(loop,gtc,inputs)
    from latent_representation import compile_mul, exact_kernel
    from engine import compile_graph
    from bench import selector
    d=json.load(gzip.open(base/"shtuka-r7/llm/development-and-frozen-receipt.json.gz"))
    h=json.load(gzip.open(base/"shtuka-r7/llm/heldout-receipt.json.gz"))
    f=json.loads((base/"shtuka-r12/llm/frozen.json").read_bytes());early=json.loads((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())
    assert early["r12_fit_sha256"]==r4.sha((base/"shtuka-r12/llm/frozen.json").read_bytes())
    assert r4.sha((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())==(base/"shtuka-r12b/llm/early-exit/frozen.sha256").read_text().strip()
    cases=r6.panel(base)
    assert r4.sha(r4.panel_bytes(cases))==r6.FRESH_SHA
    # Independent deterministic ring control: in GF(2^k) 1+1=0, whereas
    # the exact primitive operator in the model's own kernel is + modulo 8.
    ideal=exact_kernel()
    assert int(ideal[4,1,1].argmax())==2 and (1^1)==0
    arms=[];gen=r4.load_models_local(base,gtc)
    for i,(meta,k,got) in enumerate(gen):
        assert meta==d["arms"][i]["identity"]==f["arms"][i]["identity"]==early["arms"][i]["identity"]
        by=compile_mul(k)
        after,r=compile_with_admission(k,GF4096,compile_mul)
        bank,rbank=compile_with_admission(k,R1_BANK,compile_mul)
        assert not r["candidate_admitted"] and not rbank["candidate_admitted"]
        assert all(np.array_equal(by[s],after[s]) and np.array_equal(by[s],bank[s])for s in by)
        planner=d["arms"][i]["planner"];max_nll=0.
        compile_graph.cache_clear();r6.clear_metadata()
        for c,q in zip(h["test"],h["arms"][i]["test"]["per_task"]):
            a=selector(c,planner,after,True); y=np.asarray(q["true_values"])
            nll=float(-np.log(np.clip(a["p"][np.arange(len(y)),y],1e-12,1)).sum())
            max_nll=max(max_nll,abs(nll-q["selected"]["metrics"]["nll_sum"]))
            assert a["idx"]==q["selected_index"] and np.array_equal(a["p"].argmax(1),q["selected"]["prediction"])and max_nll<=r6.EPS
        # Same actual frozen selector, no fitting; independent fresh R6 fixture
        # fixed before this work. Compare full posteriors, gates and work counts.
        classes=r6.evaluator_classes()[1]
        A=[];B=[]
        for c in cases:
            A.append(r5.memo_select_and_run(c,planner,by,f["arms"][i],early["arms"][i],classes,None))
            B.append(r5.memo_select_and_run(c,planner,after,f["arms"][i],early["arms"][i],classes,None))
        metrics,rows=r6.compare_round(cases,A,B)
        for key in ["argmax_mismatches","route_mismatches","gate_mismatches","anchor_byte_mismatch_cases","final_byte_mismatch_cases","work_mismatch_cases"]:
            assert metrics[key]==0
        assert float(metrics["max_probability_delta"])==0
        row={"identity":meta,"local_kernel_sha256":got,"archive_numeric_replay":len(h["test"]),"max_archive_nll_delta":format(max_nll,'.17g'),
             "operator_entries_preserved":sum(by[s].size for s in by),"fresh":metrics,"paired_sha256":r4.sha(json.dumps(rows,sort_keys=True).encode()),"GF4096_refused":True,"bank_refused":True}
        arms.append(row); print("arm",i+1,meta["arm"],metrics["words"],"exact",flush=True)
    assert len(arms)==22
    result={"passed":True,"scope":"Frozen 22-arm actual hybrid stochastic operator model regression; rejected incompatible R1 arithmetic capability; no CCX or runtime gain to model",
            "model_candidate_admitted":False,"exact_weight_records":len(arms),"unique_weight_count":len({a["identity"]["weight_sha256"] for a in arms}),
            "source_commit":r4.git(gtc,"rev-parse","HEAD").decode().strip(),"archive_sources":archives,
            "actual_model_primitive_shape":[6,8,8,8],"semantic_domain":"learned stochastic modulo-8 recoder, not GF4096",
            "frozen_ring_add_1_1":2,"GF2_add_1_1":0,"all_arms":arms,"frozen_panel_source_sha256":r6.FRESH_SHA,"fresh_tasks":len(cases),
            "fresh_words":sum(a["fresh"]["words"] for a in arms),"archived_cases":sum(a["archive_numeric_replay"] for a in arms),
            "operator_entries_preserved":sum(a["operator_entries_preserved"] for a in arms),
            "baseline_hits":sum(a["fresh"]["baseline_hits"] for a in arms),"fallback_hits":sum(a["fresh"]["candidate_hits"] for a in arms),
            "argmax_mismatches":0,"route_mismatches":0,"gate_mismatches":0,"posterior_byte_mismatches":0,"model_weights_changed":False,
            "actual_CCX_saved_in_model":0}
    (out/"model-regression-study.json").write_text(json.dumps(result,sort_keys=True,indent=2))
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--loop",required=True);p.add_argument("--gtc",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    res=run_study({"loop":a.loop,"gtc":a.gtc,"study_output":a.out})
    print(json.dumps({k:v for k,v in res.items()if k!="all_arms"},indent=2))
