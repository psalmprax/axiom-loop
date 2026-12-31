"""R5b: dense coordinate memo with partial tree contractions.

Fresh independent confirmation of the initial R5 memo's operation saving, with
a vectorized bounded cache and exact original batch-path arithmetic on only
unseen coordinate classes. The original R4 posterior evaluator remains the
baseline; no ranker, model parameter, heldout label or entropy threshold tuned.
"""
from __future__ import annotations
from pathlib import Path
from collections import OrderedDict,defaultdict
from functools import lru_cache
import argparse,gzip,itertools,json,time
import numpy as np
from . import learning as canonical
from . import learning_r4 as r4
from . import learning_r5 as r5

SEED=2026123110
FRESH_SHA="e5cb377533c580c1e2d9848614a75dd712eadc29307c6c4a030443c0809151d5"
CAP=r5.MAX_ENTRIES
EPS=r5.EPS

@lru_cache(maxsize=16384)
def has_mul(e):
    return e[0]=="x"or (e[0]not in ("v","c")and(has_mul(e[1])or has_mul(e[2])))
@lru_cache(maxsize=32768)
def normkey(e,s):return (e,s if has_mul(e)else "-")
@lru_cache(maxsize=32)
def contraction_path(n):
    a=np.empty((n,8));k=np.empty((8,8,8))
    return np.einsum_path("bi,bj,ijk->bk",a,a,k,optimize=True)[0]

class DenseMemo:
    def __init__(self,kmap,cap=CAP):
        if not isinstance(cap,int)or isinstance(cap,bool)or cap<0 or cap>CAP:raise ValueError("capacity")
        if any(v.flags.writeable for v in kmap.values()):raise ValueError("immutable kernel")
        self.owner=kmap;self.owner_sha=r5.SessionMemo.kernel_hash(kmap)
        self.cap=cap;self.slots=OrderedDict();self.blocked=set();self.allocated=0;self.peak=0;self.counts=defaultdict(int)
    def validate_owner(self,kmap):
        if kmap is not self.owner or any(v.flags.writeable for v in kmap.values())or r5.SessionMemo.kernel_hash(kmap)!=self.owner_sha:raise ValueError("cache model identity")
    def peek(self,token):
        q=self.slots.get(token)
        if q is not None:self.slots.move_to_end(token)
        return q
    def _remove(self,token):
        z=self.slots.pop(token,None)
        if z is not None:self.allocated-=len(z["valid"])
    def _quarantine(self,token):
        self._remove(token);self.blocked.add(token);self.counts["quarantined_tokens"]+=1
    def get(self,token,codes):
        slot=self.peek(token)
        if slot is None:return None
        if not slot["valid"][codes].all():return None
        self.counts[token[0]+"_hits"]+=1;self.counts[token[0]+"_rows"]+=len(codes)
        return slot["p"][codes],slot["fb"],slot["peak"]
    def put(self,token,codes,p,fb=0,peak=0):
        size=token[3]
        if token in self.blocked or size>self.cap or not self.cap:return
        # Vectorized, exact duplicate-context consistency before publication.
        u,idx,inv=np.unique(codes,return_index=True,return_inverse=True)
        if not np.array_equal(p,p[idx][inv]):self._quarantine(token);return
        slot=self.peek(token)
        if slot is None:
            while self.allocated+size>self.cap:
                self._remove(next(iter(self.slots)));self.counts["evicted"]+=1
            slot={"p":np.empty((size,8),np.float64),"valid":np.zeros(size,bool),"fb":fb,"peak":peak}
            self.slots[token]=slot;self.allocated+=size;self.peak=max(self.peak,self.allocated)
        else:
            old=slot["valid"][u]
            if (slot["fb"],slot["peak"])!=(fb,peak)or (old.any()and not np.array_equal(slot["p"][u[old]],p[idx[old]])):
                self._quarantine(token);return
            self.counts["identical_recomputed_rows"]+=int(old.sum())
        slot["p"][u]=p[idx];slot["valid"][u]=True
    def report(self):
        return {**self.counts,"allocated_rows":self.allocated,"peak_allocated_rows":self.peak,"blocked_tokens":len(self.blocked),
                "posterior_payload_bytes":self.allocated*64,"peak_payload_bytes":self.peak*64,"payload_cap_bytes":self.cap*64}

def make_classes():
    from engine import Evaluator
    from axiom_gtc.r38_dependency_geometry import OPS
    Counting,Structural=r4.evaluator_classes()
    class CountRows:
        def bind(self,x):
            self.tree_row_evals=0;self.logical_requests=0
        def tree(self,e,s):
            if self.key(e,s)not in self.tree_cache and e[0]in OPS:self.tree_row_evals+=self.n
            return super().tree(e,s)
    class BaseCounting(CountRows,Counting):
        def __init__(self,x,kmap,memo):
            super().__init__(x,kmap);self.bind(x)
        def run(self,e,s):
            self.logical_requests+=int(self.key(e,s)not in self.cache)
            return Counting.run(self,e,s)
    class BaseStructural(CountRows,Structural):
        def __init__(self,x,kmap,memo):
            super().__init__(x,kmap);self.bind(x)
        def reference(self,e,s):
            self.logical_requests+=int(self.key(e,s)not in self.cache)
            return Counting.run(self,e,s)
        def run(self,e,s):
            self.logical_requests+=int(self.key(e,s)not in self.cache)
            return Structural.run(self,e,s)
    class DenseTree:
        def bind(self,memo):
            memo.validate_owner(self.kmap);self.memo=memo;self.mode="ref";self.codes={};self.logical_requests=0;self.tree_row_evals=0
        def key(self,e,s):return normkey(e,s)
        def context(self,mode,e,s):
            d=r5.dependencies(e)
            if d not in self.codes:
                values=np.zeros(self.n,np.int64)
                for i in d:
                    if i>=self.x.shape[1]:raise ValueError("dependency domain")
                    values=values*8+self.x[:,i]
                self.codes[d]=values
            return (mode,self.key(e,s),self.n,8**len(d)),self.codes[d]
        def reference(self,e,s):
            self.mode="ref";key=self.key(e,s)
            if key in self.cache:return self.cache[key]
            self.logical_requests+=1
            token,codes=self.context("ref_root",e,s);z=self.memo.get(token,codes)
            if z is not None:self.cache[key]=z;return z
            z=Counting.run(self,e,s);self.memo.put(token,codes,*z)
            return z
        def tree(self,e,s):
            key=self.key(e,s)
            if key in self.tree_cache:return self.tree_cache[key]
            if e[0]not in OPS:
                return Evaluator.tree(self,e,s)  # leaf lookup cheaper than memo
            token,codes=self.context(self.mode+"_tree",e,s)
            cached=self.memo.get(token,codes)
            if cached is not None:self.tree_cache[key]=cached[0];return cached[0]
            slot=self.memo.peek(token)
            # If no cache is allowed, original whole-row evaluation is preserved.
            allowed=token not in self.memo.blocked and token[3]<=self.memo.cap and self.memo.cap>0
            valid=slot["valid"][codes]if slot is not None else np.zeros(self.n,dtype=bool)
            if not allowed:valid=np.zeros(self.n,dtype=bool)
            missing=np.flatnonzero(~valid)
            if allowed:
                unique,first,inv=np.unique(codes[missing],return_index=True,return_inverse=True)
                ix=missing[first]
            else:ix=missing;inv=np.arange(len(missing))
            a,b=e[1:];l=self.tree(a,s);r=self.tree(b,s);k=self.kmap[s][OPS.index(e[0])]
            # Exact same contraction order as Evaluator.tree for original n,
            # even if the subset is smaller. Preserve historical fallback semantics
            # (including independent treatment of aliased latent child in fallback).
            if a[0]not in OPS:v=np.einsum("bi,bik->bk",r[ix],k[self.value(a)[ix]])
            elif b[0]not in OPS:v=np.einsum("bi,bik->bk",l[ix],k[:,self.value(b)[ix],:].transpose(1,0,2))
            else:v=np.einsum("bi,bj,ijk->bk",l[ix],r[ix],k,optimize=contraction_path(self.n))
            p=np.empty((self.n,8),np.float64)
            if valid.any():p[valid]=slot["p"][codes[valid]]
            p[missing]=v[inv]
            self.tree_ops+=1;self.tree_row_evals+=len(ix)
            self.memo.counts["partial_tree_rows_saved"]+=self.n-len(ix)
            self.tree_cache[key]=p
            self.memo.put(token,codes,p)
            return p
    class DenseCounting(DenseTree,Counting):
        def __init__(self,x,kmap,memo):
            super().__init__(x,kmap);self.bind(memo)
        def run(self,e,s):return self.reference(e,s)
    class DenseStructural(DenseTree,Structural):
        def __init__(self,x,kmap,memo):
            super().__init__(x,kmap);self.bind(memo)
        def run(self,e,s):
            self.mode="supp";key=self.key(e,s)
            if key in self.cache:return self.cache[key]
            self.logical_requests+=1
            token,codes=self.context("supp_graph",e,s)
            z=self.memo.get(token,codes)
            if z is not None:self.cache[key]=z;return z
            self.external_calls+=1;return self._memo_marginal(e,s,lookup=False)
        def _marginal(self,e,s):return self._memo_marginal(e,s,lookup=True)
        def _memo_marginal(self,e,s,lookup):
            key=self.key(e,s)
            if key in self.cache:self.internal_cache_hits+=1;return self.cache[key]
            token,codes=self.context("supp_graph",e,s)
            if lookup:
                z=self.memo.get(token,codes)
                if z is not None:self.cache[key]=z;return z
            z=Structural._marginal(self,e,s);self.memo.put(token,codes,*z);return z
    return (BaseCounting,BaseStructural),(DenseCounting,DenseStructural)

def panel(base):
    from fresh import generate,sig
    d=json.load(gzip.open(base/"shtuka-r7/llm/development-and-frozen-receipt.json.gz"))
    h=json.load(gzip.open(base/"shtuka-r7/llm/heldout-receipt.json.gz"))
    old=d["train"]+d["calibration"]+h["test"]+h["stress"]
    for name in ("shtuka-r10","shtuka-r11","shtuka-r12"):old+=json.loads((base/name/"llm/fresh-panel.json").read_bytes())
    old+=r4.make_panel(base)+r5.make_panel(base)
    out=generate(old,seed=SEED)
    if {sig(c)for c in out}&{sig(c)for c in old}:raise RuntimeError("fresh signature leakage")
    return out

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
    old,new=make_classes();arms=[];records=[]
    for i,(meta,k,got)in enumerate(r4.load_models_local(base,gtc)):
        if not meta==d["arms"][i]["identity"]==f["arms"][i]["identity"]==early["arms"][i]["identity"]:raise RuntimeError("weight identity")
        by=compile_mul(k)
        for v in by.values():v.setflags(write=False)
        planner=d["arms"][i]["planner"];compile_graph.cache_clear();r5.dependencies.cache_clear();has_mul.cache_clear();normkey.cache_clear()
        # Verify the original frozen checkpoint's archived numeric inference.
        max_nll=0.
        for c,r in zip(h["test"],h["arms"][i]["test"]["per_task"]):
            a=selector(c,planner,by,True);y=np.asarray(r["true_values"]);nll=float(-np.log(np.clip(a["p"][np.arange(len(y)),y],1e-12,1)).sum())
            max_nll=max(max_nll,abs(nll-r["selected"]["metrics"]["nll_sum"]))
            if a["idx"]!=r["selected_index"]or not np.array_equal(a["p"].argmax(1),r["selected"]["prediction"])or max_nll>EPS:raise RuntimeError("archived model drift")
        memo=DenseMemo(by)
        # Baseline and candidate both execute same R4 policy; original R4 function
        # separately retained as reference in independent tests.
        tot={"identity":meta,"local_kernel_sha256":got,"archived_byte_match":got==meta["kernel_sha256"],"archived_cases_replayed":len(h["test"]),
             "archived_nll_max_delta":canonical.dec(max_nll),"words":0,"baseline_hits":0,"candidate_hits":0,"baseline_nll":0.,"candidate_nll":0.,
             "argmax_mismatches":0,"route_mismatches":0,"gate_mismatches":0,"anchor_byte_mismatch_cases":0,"final_byte_mismatch_cases":0,"max_probability_delta":0.,
             "baseline_calls":0,"candidate_calls":0,"candidate_logical_calls":0,"baseline_entries":0,"candidate_entries":0,
             "baseline_elimination_steps":0,"candidate_elimination_steps":0,"baseline_fallback_tree_ops":0,"candidate_fallback_tree_ops":0,
             "baseline_tree_row_evals":0,"candidate_tree_row_evals":0,"baseline_elapsed_ns":0,"candidate_elapsed_ns":0}
        for j,c in enumerate(cases):
            if (i+j)%2:
                a=r5.memo_select_and_run(c,planner,by,f["arms"][i],early["arms"][i],old,None)
                b=r5.memo_select_and_run(c,planner,by,f["arms"][i],early["arms"][i],new,memo)
            else:
                b=r5.memo_select_and_run(c,planner,by,f["arms"][i],early["arms"][i],new,memo)
                a=r5.memo_select_and_run(c,planner,by,f["arms"][i],early["arms"][i],old,None)
            y=labels(c,np.asarray(c["heldout"]));delta=max(float(np.max(abs(a[1]-b[1]))),float(np.max(abs(a[2]-b[2]))))
            tot["words"]+=len(y);tot["baseline_hits"]+=int(np.sum(a[2].argmax(1)==y));tot["candidate_hits"]+=int(np.sum(b[2].argmax(1)==y))
            tot["baseline_nll"]+=float(-np.log(np.clip(a[2][np.arange(len(y)),y],1e-12,1)).sum());tot["candidate_nll"]+=float(-np.log(np.clip(b[2][np.arange(len(y)),y],1e-12,1)).sum())
            tot["max_probability_delta"]=max(tot["max_probability_delta"],delta);tot["argmax_mismatches"]+=int(np.sum(a[2].argmax(1)!=b[2].argmax(1)));tot["route_mismatches"]+=int(a[0]!=b[0]);tot["gate_mismatches"]+=int(a[3]!=b[3]);tot["anchor_byte_mismatch_cases"]+=int(not np.array_equal(a[1],b[1]));tot["final_byte_mismatch_cases"]+=int(not np.array_equal(a[2],b[2]))
            for tag,z in (("baseline",a),("candidate",b)):
                for dx,sx in (("calls","calls"),("entries","abstract_entries"),("elimination_steps","elimination_steps"),("fallback_tree_ops","fallback_tree_ops"),("tree_row_evals","tree_row_evals"),("elapsed_ns","elapsed_ns")):tot[tag+"_"+dx]+=z[4][sx]
            tot["candidate_logical_calls"]+=b[4]["logical_calls"]
            # Full R4 entrypoint independently checked on the first two tasks per arm.
            if j<2:
                ref=r4.select_and_run(c,planner,by,f["arms"][i],early["arms"][i],r4.evaluator_classes()[1],reuse=True)
                if ref[0]!=a[0]or ref[3]!=a[3]or not np.array_equal(ref[2],a[2]):raise RuntimeError("instrumented baseline drift")
            records.append({"arm":i,"case":j,"route":a[0],"candidate_route":b[0],"gate":bool(a[3]),"candidate_gate":bool(b[3]),"truth":y.tolist(),
                            "baseline_words":a[2].argmax(1).tolist(),"candidate_words":b[2].argmax(1).tolist(),"probability_delta":canonical.dec(delta),"baseline_work":a[4],"candidate_work":b[4]})
        tot["memo"]=memo.report();arms.append({k:canonical.dec(v)if type(v)is float else v for k,v in tot.items()})
        print("R5b",i,meta["arm"],tot["baseline_hits"],tot["candidate_hits"],tot["baseline_tree_row_evals"],tot["candidate_tree_row_evals"],tot["route_mismatches"],tot["memo"]["blocked_tokens"],flush=True)
    sumkeys=("words","baseline_hits","candidate_hits","baseline_nll","candidate_nll","argmax_mismatches","route_mismatches","gate_mismatches","anchor_byte_mismatch_cases","final_byte_mismatch_cases","baseline_calls","candidate_calls","candidate_logical_calls","baseline_entries","candidate_entries","baseline_elimination_steps","candidate_elimination_steps","baseline_fallback_tree_ops","candidate_fallback_tree_ops","baseline_tree_row_evals","candidate_tree_row_evals","baseline_elapsed_ns","candidate_elapsed_ns")
    total={k:sum(float(a[k])for a in arms)if k.endswith("_nll")else sum(a[k]for a in arms)for k in sumkeys};total["max_probability_delta"]=max(float(a["max_probability_delta"])for a in arms)
    passed=bool(len(arms)==22 and total["argmax_mismatches"]==total["route_mismatches"]==total["gate_mismatches"]==0 and total["max_probability_delta"]<=EPS)
    scoped=bool(passed and total["candidate_tree_row_evals"]<total["baseline_tree_row_evals"]and total["candidate_calls"]<=total["baseline_calls"]and total["candidate_entries"]<=total["baseline_entries"])
    sources=[{"repository":"psalmprax/axiom-gtc","revision":revision,"path":p,"sha256":r4.verify_source(gtc,revision,p)}for p in ["src/axiom_gtc/analytic_transformer_r33.py","src/axiom_gtc/r40_proof_gradient.py","scripts/benchmark_r37_stem_composition.py","scripts/benchmark_r37_stem_learned_composition.py","scripts/benchmark_direction7_causal_stem.py","src/axiom_gtc/r38_dependency_geometry.py"]]
    runtime_win=bool(total["candidate_elapsed_ns"]<total["baseline_elapsed_ns"])
    result={"passed":passed,"scoped_work_count_reduction":scoped,"runtime_improvement_observed":runtime_win,"scoped_efficiency_candidate":bool(scoped and runtime_win),"automatic_promotion":False,"scope":"Actual 22 frozen hybrid arithmetic model arms; separate post-R5 fresh structural confirmation of dense coordinate cache and exact original-path partial fallback-tree contractions; no retraining or natural-language claim",
            "sources":sources,"historical_source_revision":r4.GTC_PIN,"executed_source_revision":revision,"archive_sources":archives,"fresh_fixture_sha256":FRESH_SHA,
            "fresh_tasks":len(cases),"full_grid_certificate_checks":checks,"exact_weight_records":len(arms),"unique_weight_count":len({a["identity"]["weight_sha256"]for a in arms}),
            "exact_archived_kernel_hash_matches":sum(a["archived_byte_match"]for a in arms),"archived_numeric_replay_cases":sum(a["archived_cases_replayed"]for a in arms),
            "max_archived_nll_delta":canonical.dec(max(float(a["archived_nll_max_delta"])for a in arms)),"independent_r4_entrypoint_cases":len(arms)*2,
            "all_actual_model_arms":arms,"totals":{k:canonical.dec(v)if type(v)is float else v for k,v in total.items()},"matched_arm_groups":r5.metric_group(arms),
            "peak_memo_allocated_rows":max(a["memo"]["peak_allocated_rows"]for a in arms),"peak_memo_payload_bytes":max(a["memo"]["peak_payload_bytes"]for a in arms),
            "quarantined_expression_tokens":sum(a["memo"]["blocked_tokens"]for a in arms),"learned_weights_changed":False,"universal_superiority_established":False}
    result["records_sha256"]=canonical.write(out,"records.json",records);canonical.write(out,"study.json",result);return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--loop",type=Path,required=True);p.add_argument("--gtc",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    res=run_study({"r5_learning_loop":str(a.loop),"axiom-gtc":str(a.gtc),"study_output":str(a.out)})
    print(json.dumps({k:v for k,v in res.items()if k!="all_actual_model_arms"},indent=2))
    if not res["passed"]:raise SystemExit(1)
