"""Model recoder DAG: actual frozen weights, equal execution policy, exact replay."""
from pathlib import Path
import argparse,gzip,hashlib,json,time,sys
import numpy as np
from compile_recoder import compile_mul_dag
FRESH_SEED=2027010101

def prepare(loop,gtc,out):
    sys.path.insert(0,str(loop))
    from axiom_loop.nexus import learning_r4 as r4,learning_r5 as r5,learning_r5_dense as r5b,learning_r6 as r6
    inputs=out.parent/"model-pinned-inputs";inputs.mkdir(exist_ok=True)
    base,archives=r4.restore(loop,gtc,inputs)
    from fresh import generate,sig
    d=json.load(gzip.open(base/"shtuka-r7/llm/development-and-frozen-receipt.json.gz"))
    h=json.load(gzip.open(base/"shtuka-r7/llm/heldout-receipt.json.gz"))
    f=json.loads((base/"shtuka-r12/llm/frozen.json").read_bytes());early=json.loads((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())
    assert early["r12_fit_sha256"]==r4.sha((base/"shtuka-r12/llm/frozen.json").read_bytes())
    assert r4.sha((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())==(base/"shtuka-r12b/llm/early-exit/frozen.sha256").read_text().strip()
    previous=r6.panel(base)
    assert r4.sha(r4.panel_bytes(previous))==r6.FRESH_SHA
    old=d["train"]+d["calibration"]+h["test"]+h["stress"]
    for name in ("shtuka-r10","shtuka-r11","shtuka-r12"):old+=json.loads((base/name/"llm/fresh-panel.json").read_bytes())
    old+=r4.make_panel(base)+r5.make_panel(base)+r5b.panel(base)+previous
    fresh=generate(old,seed=FRESH_SEED)
    assert not {sig(c)for c in fresh}&{sig(c)for c in old}
    return r4,r5,r6,base,archives,d,h,f,early,previous,fresh

def run_study(repos):
    loop=Path(repos["loop"]).resolve();gtc=Path(repos["gtc"]).resolve();out=Path(repos["study_output"]).resolve();out.mkdir(parents=True,exist_ok=True)
    r4,r5,r6,base,archives,d,h,f,early,previous,fresh=prepare(loop,gtc,out)
    raw=r4.panel_bytes(fresh)
    assert raw==(out/"frozen-fresh-panel.json").read_bytes(), "panel differs from pre-execution commitment"
    assert r4.sha(raw)==(out/"frozen-fresh-panel.sha256").read_text().strip()
    from latent_representation import compile_mul
    from engine import compile_graph
    from bench import selector
    from fresh import labels
    from verify import symbolic
    from latent_representation import tup
    import itertools
    full_grid_checks=0
    for c in fresh:
        x=np.array(list(itertools.product(range(8)if c["kind"]=="gl-poly"else [1,3,5,7],repeat=2)));y=labels(c,x)
        for p in c["plans"]:
            assert np.array_equal(symbolic(tup(p["ast"]),x),y);full_grid_checks+=len(y)
        assert not np.array_equal(symbolic(("p",tup(c["plans"][0]["ast"]),("c",1)),x),y)
    arms=[];gen=r4.load_models_local(base,gtc)
    for i,(meta,k,got) in enumerate(gen):
        assert meta==d["arms"][i]["identity"]==f["arms"][i]["identity"]==early["arms"][i]["identity"]
        # Alternate order per arm and repeat setup with no cache between rounds.
        times=[]
        for rep in range(10):
            if (i+rep)%2:
                t=time.perf_counter_ns();after,m=compile_mul_dag(k);b=time.perf_counter_ns()-t
                t=time.perf_counter_ns();by=compile_mul(k);a=time.perf_counter_ns()-t
            else:
                t=time.perf_counter_ns();by=compile_mul(k);a=time.perf_counter_ns()-t
                t=time.perf_counter_ns();after,m=compile_mul_dag(k);b=time.perf_counter_ns()-t
            assert all(np.array_equal(by[s],after[s])for s in by)
            times.append({"baseline_ns":a,"candidate_ns":b})
        planner=d["arms"][i]["planner"];max_nll=0.
        compile_graph.cache_clear();r6.clear_metadata()
        for c,q in zip(h["test"],h["arms"][i]["test"]["per_task"]):
            a=selector(c,planner,after,True); y=np.asarray(q["true_values"])
            nll=float(-np.log(np.clip(a["p"][np.arange(len(y)),y],1e-12,1)).sum())
            max_nll=max(max_nll,abs(nll-q["selected"]["metrics"]["nll_sum"]))
            assert a["idx"]==q["selected_index"] and np.array_equal(a["p"].argmax(1),q["selected"]["prediction"])and max_nll<=r6.EPS
        classes=r6.evaluator_classes()[1]
        panels={}
        for name,cases in [("prior_r6",previous),("fresh",fresh)]:
            A=[];B=[]
            # cold paired actual end-to-end including setup
            for candidate in ([True,False] if i%2 else [False,True]):
                start=time.perf_counter_ns();compile_graph.cache_clear();r6.clear_metadata()
                km=compile_mul_dag(k)[0] if candidate else compile_mul(k)
                rows=[r5.memo_select_and_run(c,planner,km,f["arms"][i],early["arms"][i],classes,None)for c in cases]
                elapsed=time.perf_counter_ns()-start
                if candidate:B=rows;ct=elapsed
                else:A=rows;bt=elapsed
            metrics,rows=r6.compare_round(cases,A,B)
            for key in ["argmax_mismatches","route_mismatches","gate_mismatches","anchor_byte_mismatch_cases","final_byte_mismatch_cases","work_mismatch_cases"]:assert metrics[key]==0
            assert float(metrics["max_probability_delta"])==0
            panels[name]={"metrics":metrics,"baseline_ns":bt,"candidate_ns":ct,"paired_sha256":r4.sha(json.dumps(rows,sort_keys=True).encode())}
        row={"identity":meta,"local_kernel_sha256":got,"archive_numeric_replay":len(h["test"]),"max_archive_nll_delta":format(max_nll,'.17g'),
             "compile":m,"paired_compile_times":times,"panels":panels}
        arms.append(row); print("arm",i+1,meta["arm"],panels["fresh"]["metrics"]["words"],"exact",flush=True)
    assert len(arms)==22
    totals={}
    for name in ["prior_r6","fresh"]:
        p=[a["panels"][name]for a in arms]
        totals[name]={"words":sum(z["metrics"]["words"]for z in p),"baseline_hits":sum(z["metrics"]["baseline_hits"]for z in p),"candidate_hits":sum(z["metrics"]["candidate_hits"]for z in p),
                      "baseline_ns":sum(z["baseline_ns"]for z in p),"candidate_ns":sum(z["candidate_ns"]for z in p),"candidate_faster_arms":sum(z["candidate_ns"]<z["baseline_ns"]for z in p)}
    result={"passed":True,"scope":"Actual 22 frozen learned modulo-8 recoder kernels; exact stochastic action-sequence prefix reuse, not quantum gate reduction, retraining or physical advantage",
            "model_candidate_correct":True,"exact_weight_records":len(arms),"unique_weight_count":len({a["identity"]["weight_sha256"] for a in arms}),
            "source_commit":r4.git(gtc,"rev-parse","HEAD").decode().strip(),"archive_sources":archives,
            "all_arms":arms,"prior_r6_fixture_sha256":r6.FRESH_SHA,"fresh_fixture_sha256":r4.sha(raw),"fresh_seed":FRESH_SEED,"full_grid_certificate_checks":full_grid_checks,
            "archived_cases":sum(a["archive_numeric_replay"] for a in arms),"operator_entries_preserved":sum(a["compile"]["output_entries"] for a in arms),
            "baseline_probability_contractions":sum(a["compile"]["baseline_probability_contractions"]for a in arms),
            "candidate_probability_contractions":sum(a["compile"]["dag_probability_contractions"]for a in arms),
            "baseline_compile_ns":sum(t["baseline_ns"]for a in arms for t in a["paired_compile_times"]),
            "candidate_compile_ns":sum(t["candidate_ns"]for a in arms for t in a["paired_compile_times"]),
            "totals":totals,"argmax_mismatches":0,"route_mismatches":0,"gate_mismatches":0,"posterior_byte_mismatches":0,"model_weights_changed":False,"actual_CCX_saved_in_model":0}
    (out/"model-dag-study.json").write_text(json.dumps(result,sort_keys=True,indent=2))
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--loop",required=True);p.add_argument("--gtc",required=True);p.add_argument("--out",required=True);p.add_argument("--freeze-only",action="store_true");a=p.parse_args()
    o=Path(a.out).resolve();o.mkdir(parents=True,exist_ok=True)
    if a.freeze_only:
        r4,*_,fresh=prepare(Path(a.loop).resolve(),Path(a.gtc).resolve(),o)
        raw=r4.panel_bytes(fresh);(o/"frozen-fresh-panel.json").write_bytes(raw);(o/"frozen-fresh-panel.sha256").write_text(r4.sha(raw)+"\n")
        print("frozen",r4.sha(raw),len(fresh))
    else:
        res=run_study({"loop":a.loop,"gtc":a.gtc,"study_output":a.out})
        print(json.dumps({k:v for k,v in res.items()if k!="all_arms"},indent=2))
