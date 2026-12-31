"""R5 actual hybrid inference: bounded cross-task context memoization.

The R4 selector, gate, weights, stochastic fallback and dependency-cut evaluator
remain unchanged. Reuse an evaluated row only within the same model kernel,
expression/style, exact/equivalent evaluator namespace, and batch size, keyed
by its free input coordinates. Partial batch misses execute with the original
batch shape. If a recomputed row is not byte-identical, that expression namespace
is quarantined for further reuse. No hidden target labels enter inference.
"""
from __future__ import annotations
from pathlib import Path
from collections import OrderedDict,defaultdict
from functools import lru_cache
import argparse,gzip,hashlib,itertools,json,time
import numpy as np
from . import learning as canonical
from . import learning_r4 as r4

SEEDS=(2026123108,2026123109)
FRESH_SHA="429a20a22f8150c98f805045aa22884eb6f0279f9fffd0b1c36b94f471c66cce"
MAX_ENTRIES=32768
MAX_TOKENS=65536
EPS=2e-10

@lru_cache(maxsize=16384)
def dependencies(e):
    if e[0]=="v":return (int(e[1]),)
    if e[0]=="c":return ()
    return tuple(sorted(set(dependencies(e[1]))|set(dependencies(e[2]))))

class SessionMemo:
    """Bounded per-weight, per-algorithm coordinate cache; no cross-model reuse."""
    def __init__(self,kmap,cap=MAX_ENTRIES):
        if not isinstance(cap,int)or isinstance(cap,bool)or cap<0 or cap>MAX_ENTRIES:raise ValueError("memo capacity")
        if any(v.flags.writeable for v in kmap.values()):raise ValueError("kernel must be immutable")
        self.owner=kmap;self.owner_sha=self.kernel_hash(kmap);self.cap=cap;self.tokens={};self.blocked=set();self.rows=OrderedDict()
        self.counters=defaultdict(int)
    @staticmethod
    def kernel_hash(kmap):
        h=hashlib.sha256()
        for name,v in sorted(kmap.items()):
            h.update(str((name,v.shape,v.dtype.str)).encode());h.update(v.tobytes())
        return h.hexdigest()
    def validate_owner(self,kmap):
        if kmap is not self.owner or any(v.flags.writeable for v in kmap.values())or self.kernel_hash(kmap)!=self.owner_sha:raise ValueError("cache model identity")
    def keys(self,mode,e,normalized_key,x):
        d=dependencies(e);token=(mode,normalized_key,len(x))
        if token not in self.tokens:
            if len(self.tokens)>=MAX_TOKENS:return None,None
            self.tokens[token]=len(self.tokens)
        t=self.tokens[token]
        if t in self.blocked or not self.cap:return None,None
        if d and max(d)>=x.shape[1]:raise ValueError("dependency outside input shape")
        return t,[(t,tuple(int(row[i])for i in d))for row in x]
    def get(self,mode,e,key,x):
        token,keys=self.keys(mode,e,key,x)
        if keys is None:return None
        values=[]
        for k in keys:
            v=self.rows.get(k)
            if v is None:
                self.counters[mode+"_miss"]+=1
                return None
            values.append(v)
        for k in keys:self.rows.move_to_end(k)
        ar=np.stack([v[0]for v in values])
        fb,peak=values[0][1:]
        if any(v[1:]!=(fb,peak)for v in values):raise RuntimeError("memo metadata")
        self.counters[mode+"_hits"]+=1;self.counters[mode+"_hit_rows"]+=len(values)
        return ar,fb,peak
    def put(self,mode,e,key,x,p,fb=0,peak=0):
        token,keys=self.keys(mode,e,key,x)
        if keys is None:return
        # Any observed floating nonidentity invalidates this exact namespace rather
        # than treating an epsilon-numeric tie as interchangeable selector input.
        seen={}
        for k,row in zip(keys,p):
            previous=self.rows.get(k,seen.get(k))
            if previous is not None and (not np.array_equal(previous[0],row)or previous[1:]!=(fb,peak)):
                self.blocked.add(token);self.counters[mode+"_quarantined_tokens"]+=1
                for old in [q for q in self.rows if q[0]==token]:del self.rows[old]
                return
            seen[k]=(row,fb,peak)
        for k,row in zip(keys,p):
            if k in self.rows:self.rows.move_to_end(k);self.counters[mode+"_recomputed_identical_rows"]+=1
            else:
                v=np.array(row,dtype=np.float64,copy=True);v.setflags(write=False)
                self.rows[k]=(v,fb,peak)
                if len(self.rows)>self.cap:
                    self.rows.popitem(last=False);self.counters["evicted"]+=1
                self.counters["peak_entries"]=max(self.counters["peak_entries"],len(self.rows))
    def report(self):
        return {**self.counters,"retained_entries":len(self.rows),"tokens":len(self.tokens),
                "blocked_tokens":len(self.blocked),"posterior_payload_bytes":sum(v[0].nbytes for v in self.rows.values()),
                "payload_cap_bytes":self.cap*8*8}

def make_memo_classes():
    Counting,Structural=r4.evaluator_classes()
    class TreeMemo:
        def bind(self,memo):
            memo.validate_owner(self.kmap);self.memo=memo;self.mode="ref";self.logical_requests=0
        def tree(self,e,s):
            key=self.key(e,s)
            if key in self.tree_cache:return self.tree_cache[key]
            tag=self.mode+"_tree"
            z=self.memo.get(tag,e,key,self.x)
            if z is not None:self.tree_cache[key]=z[0];return z[0]
            p=super().tree(e,s);self.memo.put(tag,e,key,self.x,p)
            return p
        def reference(self,e,s):
            self.mode="ref";key=self.key(e,s)
            if key in self.cache:return self.cache[key]
            self.logical_requests+=1
            z=self.memo.get("ref_root",e,key,self.x)
            if z is not None:self.cache[key]=z;return z
            z=Counting.run(self,e,s);self.memo.put("ref_root",e,key,self.x,*z)
            return z
    class MemoCounting(TreeMemo,Counting):
        def __init__(self,x,kmap,memo):
            super().__init__(x,kmap);self.bind(memo)
        def run(self,e,s):return self.reference(e,s)
    class MemoStructural(TreeMemo,Structural):
        def __init__(self,x,kmap,memo):
            super().__init__(x,kmap);self.bind(memo)
        def run(self,e,s):
            self.mode="supp";key=self.key(e,s)
            if key in self.cache:return self.cache[key]
            self.logical_requests+=1
            z=self.memo.get("supp_graph",e,key,self.x)
            if z is not None:self.cache[key]=z;return z
            self.external_calls+=1
            return self._memo_marginal(e,s,lookup=False)
        def _marginal(self,e,s):return self._memo_marginal(e,s,lookup=True)
        def _memo_marginal(self,e,s,lookup):
            key=self.key(e,s)
            if key in self.cache:self.internal_cache_hits+=1;return self.cache[key]
            if lookup:
                z=self.memo.get("supp_graph",e,key,self.x)
                if z is not None:self.cache[key]=z;return z
            z=Structural._marginal(self,e,s)
            self.memo.put("supp_graph",e,key,self.x,*z)
            return z
    return MemoCounting,MemoStructural

def make_panel(base):
    from fresh import generate,sig
    d=json.load(gzip.open(base/"shtuka-r7/llm/development-and-frozen-receipt.json.gz"))
    h=json.load(gzip.open(base/"shtuka-r7/llm/heldout-receipt.json.gz"))
    old=d["train"]+d["calibration"]+h["test"]+h["stress"]
    for name in ("shtuka-r10","shtuka-r11","shtuka-r12"):
        old+=json.loads((base/name/"llm/fresh-panel.json").read_bytes())
    # R4 panel excluded as identity only; no R4 outcomes consulted.
    old+=r4.make_panel(base)
    out=[]
    for seed in SEEDS:
        p=generate(old+out,seed=seed)
        if {sig(c)for c in p}&{sig(c)for c in old+out}:raise RuntimeError("fresh signature leakage")
        out+=p
    return out

def memo_select_and_run(c,planner,by,armfit,early,classes,memo):
    """Same archived R4 route selection, plus per-session memoized execution."""
    from latent_representation import tup,choose
    from axiom_gtc.r38_dependency_geometry import cost
    from geometry import blend,routes
    st=time.perf_counter_ns()
    method=planner["chosen"];params=planner["params"];plans=[(tup(z["ast"]),z["style"])for z in c["plans"]]
    e0=classes[0](np.asarray(c["proposal"]),by,memo);probs=[];fts=[]
    if method in ("baseline","fit-fixed","cost-only"):
        idx=0 if method=="baseline"else params["fit_fixed"]if method=="fit-fixed"else min(range(12),key=lambda j:(cost(plans[j][0]),j))
    else:
        for e,s in plans:
            p,fb,_=e0.run(e,s);probs.append(p);fts.append((fb,cost(e)))
        consensus=np.mean(probs,axis=0);X=[]
        for i,(p,(fb,cst))in enumerate(zip(probs,fts)):
            v=np.sort(p,axis=1);en=float(np.mean(-np.sum(p*np.log(np.clip(p,1e-12,1)),axis=1)));conf=float(np.mean(v[:,-1]));margin=float(np.mean(v[:,-1]-v[:,-2]));tv=float(.5*np.abs(p-consensus).sum(1).mean())
            row=[en,conf,margin,tv,np.log1p(cst),c["rank"]/8,c["degree"]/8,float(c["kind"]=="su"),float(fb)]
            row.extend(float(i==j)for j in range(12));X.append(row)
        idx=choose(method,np.array(X),params)
    e1=classes[1](np.asarray(c["heldout"]),by,memo)
    B,fb,_=e1.reference(*plans[idx])
    entropy=float(np.mean(-np.sum(B*np.log(np.maximum(B,1e-14)),axis=1)))
    use=armfit["chosen"]!="r9"and entropy>early["threshold"]
    if use:
        P=np.stack([e1.run(e,s)[0]for e,s in plans]);Q,_=blend(routes(P,B),armfit["models"],armfit["chosen"])
    else:Q=B
    evs=[e0,e1]
    work={"calls":sum(e.external_calls for e in evs),"logical_calls":sum(e.logical_requests for e in evs),
          "abstract_entries":sum(e.abstract_entries for e in evs),"elimination_steps":sum(e.exact_steps for e in evs),
          "fallback_tree_ops":sum(e.tree_ops for e in evs),"tree_row_evals":sum(getattr(e,"tree_row_evals",0)for e in evs),"elapsed_ns":time.perf_counter_ns()-st,
          "structural_cuts":sum(getattr(e,"independent_cuts",0)+getattr(e,"copy_cuts",0)+getattr(e,"fixed_cuts",0)for e in evs)}
    return idx,B,Q,use,work

def metric_group(arms):
    """Matched actual entangled vs classical/product/dephased controls; no weight change."""
    groups=defaultdict(lambda:{"arms":0,"words":0,"hits":0,"nll":0.,"calls":0,"tree_ops":0,"scope_entries":0})
    for a in arms:
        ident=a["identity"];name=ident["arm"]
        if ident["series"]=="R40":
            kind="coherent"if "quantum"in name else "classical"if "classical"in name else "product"
        else:
            kind={"E":"coherent","C":"classical","P":"product","D":"dephased"}[name.split("-")[-1]]
        # Duplicate R46 D and C weight identity records are retained and explicitly disclosed.
        g=groups[f'{ident["series"]}:{kind}'];g["arms"]+=1;g["words"]+=a["words"];g["hits"]+=a["candidate_hits"];g["nll"]+=float(a["candidate_nll"])
        g["calls"]+=a["candidate_calls"];g["tree_ops"]+=a["candidate_fallback_tree_ops"];g["scope_entries"]+=a["candidate_entries"]
    return {k:{a:canonical.dec(b)if type(b)is float else b for a,b in v.items()}for k,v in sorted(groups.items())}

def run_study(repos):
    out=Path(repos["study_output"]).resolve()
    if Path(__file__).parent.resolve()in out.parents:raise ValueError("protected output")
    out.mkdir(parents=True,exist_ok=True)
    loop=r4.checkout_root(repos,"r5_learning_loop"if "r5_learning_loop"in repos else "r4_learning_loop"if "r4_learning_loop"in repos else "axiom-loop")
    gtc=r4.checkout_root(repos,"axiom-gtc");revision=r4.git(gtc,"rev-parse","HEAD").decode().strip()
    inputs=out.parent/(out.name+"-restored-inputs");inputs.mkdir(exist_ok=True)
    base,archives=r4.restore(loop,gtc,inputs)
    from fresh import labels
    from verify import symbolic
    from latent_representation import compile_mul,tup
    from engine import compile_graph
    from bench import selector
    d=json.load(gzip.open(base/"shtuka-r7/llm/development-and-frozen-receipt.json.gz"))
    h=json.load(gzip.open(base/"shtuka-r7/llm/heldout-receipt.json.gz"))
    f=json.loads((base/"shtuka-r12/llm/frozen.json").read_bytes())
    early=json.loads((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())
    if early["r12_fit_sha256"]!=r4.sha((base/"shtuka-r12/llm/frozen.json").read_bytes())or r4.sha((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())!=(base/"shtuka-r12b/llm/early-exit/frozen.sha256").read_text().strip():raise RuntimeError("frozen policy identity")
    panel=make_panel(base);raw=r4.panel_bytes(panel)
    if r4.sha(raw)!=FRESH_SHA:raise RuntimeError("fresh panel commitment "+r4.sha(raw))
    (out/"fresh-panel.json").write_bytes(raw)
    checks=0
    for c in panel:
        x=np.array(list(itertools.product(range(8)if c["kind"]=="gl-poly"else [1,3,5,7],repeat=2)));y=labels(c,x)
        for p in c["plans"]:
            if not np.array_equal(symbolic(tup(p["ast"]),x),y):raise RuntimeError("modular certificate")
            checks+=len(y)
        if np.array_equal(symbolic(("p",tup(c["plans"][0]["ast"]),("c",1)),x),y):raise RuntimeError("bad route passed")
    _,R4=r4.evaluator_classes();memo_classes=make_memo_classes()
    rows=[];arms=[]
    for i,(meta,k,got)in enumerate(r4.load_models_local(base,gtc)):
        if not meta==d["arms"][i]["identity"]==f["arms"][i]["identity"]==early["arms"][i]["identity"]:raise RuntimeError("weight identity")
        by=compile_mul(k)
        for v in by.values():v.setflags(write=False)
        planner=d["arms"][i]["planner"];compile_graph.cache_clear();dependencies.cache_clear()
        # Entire prior archived R7 test numerical identity, independently of memo.
        mismatch=0;max_nll=0.
        for c,r in zip(h["test"],h["arms"][i]["test"]["per_task"]):
            a=selector(c,planner,by,True);y=np.asarray(r["true_values"])
            nll=float(-np.log(np.clip(a["p"][np.arange(len(y)),y],1e-12,1)).sum())
            max_nll=max(max_nll,abs(nll-r["selected"]["metrics"]["nll_sum"]))
            mismatch+=int(a["idx"]!=r["selected_index"]or not np.array_equal(a["p"].argmax(1),r["selected"]["prediction"]))
        if mismatch or max_nll>EPS:raise RuntimeError("archived model numerical replay drift")
        memo=SessionMemo(by)
        # One cold session for the entire fresh task sequence; baseline does not
        # retain posterior results across tasks, as in R4. Alternate wall-time order.
        tot={"identity":meta,"local_kernel_sha256":got,"archived_byte_match":got==meta["kernel_sha256"],
             "archived_cases_replayed":len(h["test"]),"archived_nll_max_delta":canonical.dec(max_nll),"words":0,
             "baseline_hits":0,"candidate_hits":0,"baseline_nll":0.,"candidate_nll":0.,"argmax_mismatches":0,
             "route_mismatches":0,"gate_mismatches":0,"anchor_byte_mismatch_cases":0,"final_byte_mismatch_cases":0,
             "max_probability_delta":0.,"baseline_calls":0,"candidate_calls":0,"candidate_logical_calls":0,
             "baseline_entries":0,"candidate_entries":0,"baseline_elimination_steps":0,"candidate_elimination_steps":0,
             "baseline_fallback_tree_ops":0,"candidate_fallback_tree_ops":0,"baseline_elapsed_ns":0,"candidate_elapsed_ns":0}
        for j,c in enumerate(panel):
            if (i+j)%2:
                a=r4.select_and_run(c,planner,by,f["arms"][i],early["arms"][i],R4,reuse=True)
                b=memo_select_and_run(c,planner,by,f["arms"][i],early["arms"][i],memo_classes,memo)
            else:
                b=memo_select_and_run(c,planner,by,f["arms"][i],early["arms"][i],memo_classes,memo)
                a=r4.select_and_run(c,planner,by,f["arms"][i],early["arms"][i],R4,reuse=True)
            y=labels(c,np.asarray(c["heldout"]));delta=max(float(np.max(abs(a[1]-b[1]))),float(np.max(abs(a[2]-b[2]))))
            ah=int(np.sum(a[2].argmax(1)==y));bh=int(np.sum(b[2].argmax(1)==y));al=float(-np.log(np.clip(a[2][np.arange(len(y)),y],1e-12,1)).sum());bl=float(-np.log(np.clip(b[2][np.arange(len(y)),y],1e-12,1)).sum())
            tot["words"]+=len(y);tot["baseline_hits"]+=ah;tot["candidate_hits"]+=bh;tot["baseline_nll"]+=al;tot["candidate_nll"]+=bl
            tot["max_probability_delta"]=max(tot["max_probability_delta"],delta);tot["argmax_mismatches"]+=int(np.sum(a[2].argmax(1)!=b[2].argmax(1)));tot["route_mismatches"]+=int(a[0]!=b[0]);tot["gate_mismatches"]+=int(a[3]!=b[3]);tot["anchor_byte_mismatch_cases"]+=int(not np.array_equal(a[1],b[1]));tot["final_byte_mismatch_cases"]+=int(not np.array_equal(a[2],b[2]))
            for tag,z in (("baseline",a),("candidate",b)):
                for dst,src in (("calls","calls"),("entries","abstract_entries"),("elimination_steps","elimination_steps"),("fallback_tree_ops","fallback_tree_ops"),("elapsed_ns","elapsed_ns")):tot[tag+"_"+dst]+=z[4][src]
            tot["candidate_logical_calls"]+=b[4]["logical_calls"]
            rows.append({"arm":i,"case":j,"seed_group":j//24,"route":a[0],"candidate_route":b[0],"gate":bool(a[3]),"candidate_gate":bool(b[3]),"truth":y.tolist(),
                         "baseline_words":a[2].argmax(1).tolist(),"candidate_words":b[2].argmax(1).tolist(),
                         "anchor_byte_identical":bool(np.array_equal(a[1],b[1])),"final_byte_identical":bool(np.array_equal(a[2],b[2])),
                         "probability_delta":canonical.dec(delta),"baseline_work":a[4],"candidate_work":b[4]})
        tot["memo"]=memo.report()
        arms.append({k:canonical.dec(v)if type(v)is float else v for k,v in tot.items()})
        print("R5 hybrid",i,meta["arm"],tot["baseline_hits"],tot["candidate_hits"],tot["baseline_fallback_tree_ops"],tot["candidate_fallback_tree_ops"],tot["route_mismatches"],tot["memo"]["blocked_tokens"],flush=True)
    sumkeys=("words","baseline_hits","candidate_hits","baseline_nll","candidate_nll","argmax_mismatches","route_mismatches","gate_mismatches","anchor_byte_mismatch_cases","final_byte_mismatch_cases",
             "baseline_calls","candidate_calls","candidate_logical_calls","baseline_entries","candidate_entries","baseline_elimination_steps","candidate_elimination_steps",
             "baseline_fallback_tree_ops","candidate_fallback_tree_ops","baseline_elapsed_ns","candidate_elapsed_ns")
    total={k:sum(float(a[k])for a in arms)if k.endswith("_nll")else sum(a[k]for a in arms)for k in sumkeys}
    max_delta=max(float(a["max_probability_delta"])for a in arms)
    total["max_probability_delta"]=max_delta
    passed=bool(len(arms)==22 and total["argmax_mismatches"]==total["route_mismatches"]==total["gate_mismatches"]==0 and max_delta<=EPS)
    # Strictly bounded per-model cache, no quality/cost promotion where regressions exist.
    work_reduction=bool(passed and total["candidate_calls"]<=total["baseline_calls"]and total["candidate_entries"]<=total["baseline_entries"]and total["candidate_fallback_tree_ops"]<total["baseline_fallback_tree_ops"])
    runtime_win=bool(total["candidate_elapsed_ns"]<total["baseline_elapsed_ns"])
    sources=[]
    for p in ["src/axiom_gtc/analytic_transformer_r33.py","src/axiom_gtc/r40_proof_gradient.py","scripts/benchmark_r37_stem_composition.py","scripts/benchmark_r37_stem_learned_composition.py","scripts/benchmark_direction7_causal_stem.py","src/axiom_gtc/r38_dependency_geometry.py"]:
        sources.append({"repository":"psalmprax/axiom-gtc","revision":revision,"path":p,"sha256":r4.verify_source(gtc,revision,p)})
    receipt={"passed":passed,"scoped_work_count_reduction":work_reduction,"runtime_improvement_observed":runtime_win,"scoped_efficiency_candidate":bool(work_reduction and runtime_win),"automatic_promotion":False,"scope":"Actual 22 frozen hybrid arithmetic model arms, cold-session coordinate memoization against exact R4 inference; no model training, no physical advantage, no natural-language generalization claim",
             "sources":sources,"historical_source_revision":r4.GTC_PIN,"executed_source_revision":revision,"archive_sources":archives,
             "fresh_fixture_sha256":FRESH_SHA,"fresh_tasks":len(panel),"full_grid_certificate_checks":checks,"exact_weight_records":len(arms),
             "unique_weight_count":len({a["identity"]["weight_sha256"]for a in arms}),"exact_archived_kernel_hash_matches":sum(a["archived_byte_match"]for a in arms),
             "archived_numeric_replay_cases":sum(a["archived_cases_replayed"]for a in arms),"max_archived_nll_delta":canonical.dec(max(float(a["archived_nll_max_delta"])for a in arms)),
             "all_actual_model_arms":arms,"totals":{k:canonical.dec(v)if type(v)is float else v for k,v in total.items()},
             "matched_arm_groups":metric_group(arms),"memo_capacity_rows_per_model":MAX_ENTRIES,"peak_memo_rows":max(a["memo"].get("peak_entries",0)for a in arms),
             "peak_memo_payload_bytes":max(a["memo"].get("peak_entries",0)*64 for a in arms),"quarantined_expression_tokens":sum(a["memo"]["blocked_tokens"]for a in arms),
             "learned_weights_changed":False,"universal_superiority_established":False}
    receipt["records_sha256"]=canonical.write(out,"records.json",rows)
    canonical.write(out,"study.json",receipt)
    return receipt
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--loop",type=Path,required=True);p.add_argument("--gtc",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    res=run_study({"r5_learning_loop":str(a.loop),"axiom-gtc":str(a.gtc),"study_output":str(a.out)})
    print(json.dumps({k:v for k,v in res.items()if k!="all_actual_model_arms"},indent=2))
    if not res["passed"]:raise SystemExit(1)
