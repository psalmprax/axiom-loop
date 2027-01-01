"""Actual archived hybrid-model arithmetic inference: exact dependency-aware structural routing.

No weight/model/policy refitting. Reconstructs immutable R7/R8/R9/R10/R11/R12
archives, checks exact weight and source identities, replays frozen R7 outputs
within numerical tolerance, and compares R12b frozen early route with an exact
cut evaluator. The stochastic semantics is preserved; no symbolic answer is
used for routing or probabilities.
"""
from __future__ import annotations
from pathlib import Path
import argparse,hashlib,gzip,io,itertools,json,math,os,subprocess,sys,time,zipfile
import numpy as np
from . import learning as canonical

GTC_PIN="c56849ff77020a9350b5e6d956039279a6d35971"
GTC_STAGE="eed94a2069f0011530ac3030bf68c30ec777ab29"
PIN_FILE=Path(__file__).with_name("learning-r4-gtc-pins.json")
ARCHIVES={
 "axiom-stem-bridge-r7":("shtuka-r7","9c6eef01f589eeefc779ba52dea93be238fad6f1281837566b7f3174051dc860"),
 "axiom-stem-representation-r8":("shtuka-r8","c6a176cc791b18899570aee9d9c1f5e492a25bda9adddb3c8fbbab0caf50906d"),
 "axiom-stem-representation-r9":("shtuka-r9","5b0fa1ed330b6f2c62734e0da91b69701ae088e813a45bd51b7db08c25b2ffff"),
 "axiom-stem-weighted-chart-r10":("shtuka-r10","cabb7f5cc67c84781d61582764df8a7ba44a581f3db6399107d579b2ac5b8cee"),
 "axiom-stem-native-integration-r11":("shtuka-r11","e8db450fe3eb7043938b1aaeae0db2863ad249ad89b24fa706a0d61a3ff06f41"),
 "axiom-stem-amplitude-r12":("shtuka-r12","ab60ba73d95aab18e82d9a4b7ffb79dcea132b15b41c3d1a142aa6a5ac77b62b"),
 "axiom-stem-r12b":("shtuka-r12b","c616db659f8941b9091b79804e9e083fc598dd669ff91192a1a606931743f4f6")}
FRESH_SEED=2026123107
FRESH_SHA="a5c3f512debf547651107ccf1042b667aab594556d7440d1e9df8fe949bd9ec2"
EPS=2e-10
sha=lambda b:hashlib.sha256(b).hexdigest()

def git(path,*args):
    return subprocess.check_output(["git","-C",str(path),*args],stderr=subprocess.DEVNULL)

def checkout_root(repos,key):
    p=repos[key]
    return Path(p["path"]if isinstance(p,dict)else p).resolve()

def verify_source(root,commit,p):
    raw=(root/p).read_bytes()
    if raw!=git(root,"show",commit+":"+p):raise ValueError("uncommitted source "+p)
    return sha(raw)

def restore(loop,gtc,out):
    base=out/"restored";base.mkdir(exist_ok=True)
    # Archives are committed in axiom-loop and independently locked here.
    loop_head=git(loop,"rev-parse","HEAD").decode().strip()
    gtc_head=git(gtc,"rev-parse","HEAD").decode().strip()
    if gtc_head not in (GTC_PIN,GTC_STAGE):raise ValueError("GTC checkout pin")
    pins=json.loads(PIN_FILE.read_bytes())
    if pins["historical_revision"]!=GTC_PIN or pins["current_revision"]!=GTC_STAGE:raise ValueError("GTC pin provenance")
    for p,h in pins["source_sha256"].items():
        if verify_source(gtc,gtc_head,p)!=h:raise ValueError("historical source drift "+p)
    archive_sources=[]
    for repo_dir,(target,h)in ARCHIVES.items():
        p=loop/"docs/evidence"/repo_dir
        m=json.loads((p/"manifest.json").read_bytes());parts=[]
        manifest_rel=str((p/"manifest.json").relative_to(loop))
        mh=verify_source(loop,loop_head,manifest_rel)
        for part in m["parts"]:
            f=p/part["name"];raw=f.read_bytes()
            if len(raw)!=part["bytes"]or sha(raw)!=part["sha256"]:raise ValueError("archive part hash")
            if verify_source(loop,loop_head,str(f.relative_to(loop)))!=part["sha256"]:raise ValueError("archive committed bytes")
            parts.append(raw)
        raw=b"".join(parts)
        if sha(raw)!=h or m["sha256"]!=h:raise ValueError("archive identity")
        z=zipfile.ZipFile(io.BytesIO(raw))
        for name in z.namelist():
            if not name.startswith("llm/")or name.endswith("/"):continue
            if ".."in Path(name).parts or Path(name).is_absolute():raise ValueError("unsafe archive path")
            f=base/target/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(z.read(name))
        archive_sources.append({"archive":repo_dir,"sha256":h,"manifest_sha256":mh})
    paths=[str(base/x/"llm")for x in ("shtuka-r12","shtuka-r10","shtuka-r9","shtuka-r8")]
    sys.path[:0]=paths+[str(gtc/"scripts"),str(gtc/"src")]
    # Verify imported modules originate from the exact restored/pinned files.
    import load_archives,bench,engine,fresh,latent_representation,geometry
    for m,p in [(load_archives,base/"shtuka-r8/llm/load_archives.py"),(bench,base/"shtuka-r9/llm/bench.py"),
                (engine,base/"shtuka-r9/llm/engine.py"),(fresh,base/"shtuka-r10/llm/fresh.py"),
                (latent_representation,base/"shtuka-r8/llm/latent_representation.py"),(geometry,base/"shtuka-r12/llm/geometry.py")]:
        if Path(m.__file__).resolve()!=p.resolve():raise ValueError("unexpected imported module "+m.__name__)
    if load_archives.ROOT!=gtc:raise ValueError("unexpected GTC root")
    return base,archive_sources

def load_models_local(base,gtc):
    """Same historical loader operations, retaining byte-hash mismatch as evidence.

    Cross-hardware BLAS changes low bits. We require exact weight bytes and
    replay frozen route selection, prediction and NLL rather than suppress
    archived byte-hash mismatch. Every new comparator/candidate uses the same
    locally reproduced weights and kernel.
    """
    import load_archives as old
    metadata=json.loads((base/"shtuka-r7/llm/checkpoint-and-plan-manifest.json").read_bytes())
    executed_revision=git(gtc,"rev-parse","HEAD").decode().strip()
    master=json.load(gzip.open(gtc/"benchmarks/coherent_residual_r33/adaptive.json.gz"))
    for m in metadata["actual_loaded_checkpoints"]:
        i=m["seed"];name=m["arm"];source=gtc/"benchmarks/r37_stem"/f"common-composed{i}"
        orig=json.loads((source/"receipt.json").read_text())["rows"][0]
        w=gtc/m["weight"];raw=w.read_bytes()
        if sha(raw)!=m["weight_sha256"]or verify_source(gtc,executed_revision,m["weight"])!=m["weight_sha256"]:raise RuntimeError("weight commitment")
        weights=dict(np.load(w,allow_pickle=False))
        if m["series"]=="R40":
            src=old.from_common(master["rows"][i],name,orig["discovery"])[0]
            model=old.ProofVJPTransformer(weights,src.engine);_,k=old.probability_kernel(old.model_logits(model,old.primitive_inputs()))
            got=sha(k.astype("<f8").tobytes())
        else:
            design,mode=name.split("-");model,_=old.make_model(master["rows"][i],orig,design,mode);model.w=weights
            t,k=old.kernel(model);got=sha(t.astype("<f8").tobytes())
        if not np.all(np.isfinite(k))or np.max(abs(k.sum(-1)-1))>EPS:raise RuntimeError("kernel normalization")
        yield m,k,got

def evaluator_classes():
    from engine import Evaluator,compile_graph
    from axiom_gtc.r38_dependency_geometry import OPS,descendants
    from functools import lru_cache
    @lru_cache(maxsize=16384)
    def latent(e):return frozenset(x for x in descendants(e)if x[0]in OPS)
    class Counting(Evaluator):
        def __init__(self,x,kmap):
            super().__init__(x,kmap);self.abstract_entries=0;self.external_calls=0
        def count_graph(self,e,s):
            if self.key(e,s)in self.cache:return
            if e[0]not in OPS:return
            first,steps,peak,fb=compile_graph(e)
            # Structural workload: scope entries visited by elimination; fallback
            # tree counted separately by exact tree kernel applications.
            if not fb:self.abstract_entries+=sum(self.n*8**len(u)for _,u,_ in steps)
        def run(self,e,s):
            self.external_calls+=int(self.key(e,s)not in self.cache)
            self.count_graph(e,s)
            return super().run(e,s)
    class Structural(Counting):
        def __init__(self,x,kmap):
            super().__init__(x,kmap);self.independent_cuts=0;self.copy_cuts=0;self.fixed_cuts=0;self.fallback_roots=0;self.internal_cache_hits=0
        def run(self,e,s):
            self.external_calls+=int(self.key(e,s)not in self.cache)
            return self._marginal(e,s)
        def _base(self,e,s):
            # No public route count here: this is an internal exact graph solve.
            self.count_graph(e,s);return Evaluator.run(self,e,s)
        def _marginal(self,e,s):
            key=self.key(e,s)
            if key in self.cache:self.internal_cache_hits+=1;return self.cache[key]
            if e[0]not in OPS:return self._base(e,s)
            _,_,peak,fb=compile_graph(e)
            if fb:self.fallback_roots+=1;return self._base(e,s)  # preserve R9 fallback semantics
            a,b=e[1:];A,B=latent(a),latent(b)
            if a!=b and A&B:return self._base(e,s) # dependent siblings require joint elimination
            if any(z[0]in OPS and compile_graph(z)[3]for z in (a,b)):return self._base(e,s)
            k=self.kmap[s][OPS.index(e[0])]
            if a==b and a[0]in OPS:
                p0,_,_=self._marginal(a,s);v=np.einsum("bi,ik->bk",p0,k[np.arange(8),np.arange(8),:])
                self.copy_cuts+=1;self.abstract_entries+=self.n*8**2
            elif a[0]not in OPS and b[0]not in OPS:
                v=k[self.value(a),self.value(b),:];self.fixed_cuts+=1;self.abstract_entries+=self.n*8
            elif a[0]not in OPS:
                p0,_,_=self._marginal(b,s);v=np.einsum("bi,bik->bk",p0,k[self.value(a)])
                self.fixed_cuts+=1;self.abstract_entries+=self.n*8**2
            elif b[0]not in OPS:
                p0,_,_=self._marginal(a,s);v=np.einsum("bi,bik->bk",p0,k[:,self.value(b),:].transpose(1,0,2))
                self.fixed_cuts+=1;self.abstract_entries+=self.n*8**2
            else:
                p0,_,_=self._marginal(a,s);q0,_,_=self._marginal(b,s)
                v=np.einsum("bi,bj,ijk->bk",p0,q0,k,optimize=True)
                self.independent_cuts+=1;self.abstract_entries+=self.n*8**3
            if np.max(abs(v.sum(1)-1))>EPS or not np.all(np.isfinite(v)):raise RuntimeError("cut normalization")
            self.cache[key]=(v,0,peak)
            return self.cache[key]
    return Counting,Structural

def make_panel(base):
    from fresh import generate,sig
    d=json.load(gzip.open(base/"shtuka-r7/llm/development-and-frozen-receipt.json.gz"))
    h=json.load(gzip.open(base/"shtuka-r7/llm/heldout-receipt.json.gz"))
    old=d["train"]+d["calibration"]+h["test"]+h["stress"]
    for name in ("shtuka-r10","shtuka-r11","shtuka-r12"):
        old+=json.loads((base/name/"llm/fresh-panel.json").read_bytes())
    p=generate(old,seed=FRESH_SEED)
    if {sig(c)for c in p}&{sig(c)for c in old}:raise RuntimeError("fresh signature leakage")
    return p

def panel_bytes(p):return json.dumps(p,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def select_and_run(c,planner,by,armfit,early,cls,*,reuse):
    from latent_representation import tup,choose
    from axiom_gtc.r38_dependency_geometry import cost
    from geometry import blend,routes
    st=time.perf_counter_ns()
    method=planner["chosen"];params=planner["params"];plans=[(tup(z["ast"]),z["style"])for z in c["plans"]]
    # Preserve exact archived proposal features: tiny rounding changes can break a
    # route tie and change the selected probability vector. Structural optimization
    # is restricted to supplemental posteriors after the original selector and gate.
    Counting=cls.__mro__[1] if reuse else cls
    e0=Counting(np.asarray(c["proposal"]),by);probs=[];fts=[]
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
    e1=cls(np.asarray(c["heldout"]),by)
    B,fb,_=Counting.run(e1,*plans[idx]) if reuse else e1.run(*plans[idx])
    entropy=float(np.mean(-np.sum(B*np.log(np.maximum(B,1e-14)),axis=1)))
    use=armfit["chosen"]!="r9"and entropy>early["threshold"]
    evs=[e0,e1]
    if use:
        e2=e1 if reuse else cls(np.asarray(c["heldout"]),by)
        if not reuse:evs.append(e2)
        P=np.stack([e2.run(e,s)[0]for e,s in plans]);Q,_=blend(routes(P,B),armfit["models"],armfit["chosen"])
    else:Q=B
    qcount=sum(e.external_calls for e in evs);count=sum(e.abstract_entries for e in evs)
    work={"calls":qcount,"abstract_entries":count,"elimination_steps":sum(e.exact_steps for e in evs),"fallback_tree_ops":sum(e.tree_ops for e in evs),
          "elapsed_ns":time.perf_counter_ns()-st,"structural_cuts":sum(getattr(e,"independent_cuts",0)+getattr(e,"copy_cuts",0)+getattr(e,"fixed_cuts",0)for e in evs)}
    return idx,B,Q,use,work

def run_study(repos):
    out=Path(repos["study_output"]).resolve()
    if Path(__file__).parent.resolve()in out.parents:raise ValueError("protected output")
    out.mkdir(parents=True,exist_ok=True)
    loop=checkout_root(repos,"r4_learning_loop"if "r4_learning_loop"in repos else "axiom-loop")
    gtc=checkout_root(repos,"r4_learning_gtc"if "r4_learning_gtc"in repos else "axiom-gtc")
    executed_revision=git(gtc,"rev-parse","HEAD").decode().strip()
    base,archives=restore(loop,gtc,out)
    from fresh import labels
    from verify import symbolic
    from latent_representation import compile_mul,tup
    from engine import compile_graph
    from bench import selector
    d=json.load(gzip.open(base/"shtuka-r7/llm/development-and-frozen-receipt.json.gz"))
    h=json.load(gzip.open(base/"shtuka-r7/llm/heldout-receipt.json.gz"))
    f=json.loads((base/"shtuka-r12/llm/frozen.json").read_bytes())
    early=json.loads((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())
    if early["r12_fit_sha256"]!=sha((base/"shtuka-r12/llm/frozen.json").read_bytes()):raise RuntimeError("frozen policy identity")
    if sha((base/"shtuka-r12b/llm/early-exit/frozen.json").read_bytes())!=(base/"shtuka-r12b/llm/early-exit/frozen.sha256").read_text().strip():raise RuntimeError("early policy commitment")
    panel=make_panel(base);raw=panel_bytes(panel)
    if sha(raw)!=FRESH_SHA:raise RuntimeError("fresh panel commitment "+sha(raw))
    (out/"fresh-panel.json").write_bytes(raw)
    # New tasks checked independently on full modular domains; do not pass truth to deployment runner.
    checks=0
    for c in panel:
        x=np.array(list(itertools.product(range(8)if c["kind"]=="gl-poly"else [1,3,5,7],repeat=2)));y=labels(c,x)
        for p in c["plans"]:
            if not np.array_equal(symbolic(tup(p["ast"]),x),y):raise RuntimeError("route certificate")
            checks+=len(y)
        if np.array_equal(symbolic(("p",tup(c["plans"][0]["ast"]),("c",1)),x),y):raise RuntimeError("bad route passed")
    Old,New=evaluator_classes();arms=[];records=[]
    for i,(meta,k,got)in enumerate(load_models_local(base,gtc)):
        if not meta==d["arms"][i]["identity"]==f["arms"][i]["identity"]==early["arms"][i]["identity"]:raise RuntimeError("arm identity")
        by=compile_mul(k);planner=d["arms"][i]["planner"];compile_graph.cache_clear()
        # Entire original frozen test panel verifies local actual weight execution.
        mismatch=0;max_nll=0.
        for c,r in zip(h["test"],h["arms"][i]["test"]["per_task"]):
            a=selector(c,planner,by,True);y=np.asarray(r["true_values"])
            nll=float(-np.log(np.clip(a["p"][np.arange(len(y)),y],1e-12,1)).sum())
            max_nll=max(max_nll,abs(nll-r["selected"]["metrics"]["nll_sum"]))
            mismatch+=int(a["idx"]!=r["selected_index"]or not np.array_equal(a["p"].argmax(1),r["selected"]["prediction"]))
        if mismatch or max_nll>EPS:raise RuntimeError("archived model numerical replay drift")
        row={"identity":meta,"local_kernel_sha256":got,"archived_byte_match":got==meta["kernel_sha256"],
             "archived_cases_replayed":len(h["test"]),"archived_argmax_or_route_mismatch":mismatch,
             "archived_nll_max_delta":canonical.dec(max_nll),"panels":[]}
        for name,cases in [("archived-stress",h["stress"]),("fresh",panel)]:
            tot={"panel":name,"words":0,"baseline_hits":0,"candidate_hits":0,"baseline_nll":0.,"candidate_nll":0.,
                 "max_probability_delta":0.,"argmax_mismatches":0,"route_mismatches":0,"gate_mismatches":0,"baseline_calls":0,"candidate_calls":0,
                 "baseline_entries":0,"candidate_entries":0,"baseline_elimination_steps":0,"candidate_elimination_steps":0,
                 "baseline_fallback_tree_ops":0,"candidate_fallback_tree_ops":0,"candidate_cuts":0,"baseline_elapsed_ns":0,"candidate_elapsed_ns":0}
            for j,c in enumerate(cases):
                # Alternating order prevents systematically warming one policy's compiler cache.
                if (i+j)%2:a=select_and_run(c,planner,by,f["arms"][i],early["arms"][i],Old,reuse=False);b=select_and_run(c,planner,by,f["arms"][i],early["arms"][i],New,reuse=True)
                else:b=select_and_run(c,planner,by,f["arms"][i],early["arms"][i],New,reuse=True);a=select_and_run(c,planner,by,f["arms"][i],early["arms"][i],Old,reuse=False)
                y=labels(c,np.asarray(c["heldout"]));delta=max(float(np.max(abs(a[1]-b[1]))),float(np.max(abs(a[2]-b[2]))))
                a_hits=int(np.sum(a[2].argmax(1)==y));b_hits=int(np.sum(b[2].argmax(1)==y));al=float(-np.log(np.clip(a[2][np.arange(len(y)),y],1e-12,1)).sum());bl=float(-np.log(np.clip(b[2][np.arange(len(y)),y],1e-12,1)).sum())
                tot["words"]+=len(y);tot["baseline_hits"]+=a_hits;tot["candidate_hits"]+=b_hits;tot["baseline_nll"]+=al;tot["candidate_nll"]+=bl
                tot["max_probability_delta"]=max(tot["max_probability_delta"],delta);tot["argmax_mismatches"]+=int(np.sum(a[2].argmax(1)!=b[2].argmax(1)));tot["route_mismatches"]+=int(a[0]!=b[0]);tot["gate_mismatches"]+=int(a[3]!=b[3])
                for tag,z in (("baseline",a),("candidate",b)):
                    for dst,src in (("calls","calls"),("entries","abstract_entries"),("elimination_steps","elimination_steps"),("fallback_tree_ops","fallback_tree_ops"),("elapsed_ns","elapsed_ns")):tot[tag+"_"+dst]+=z[4][src]
                tot["candidate_cuts"]+=b[4]["structural_cuts"]
                records.append({"arm":i,"panel":name,"case":j,"route":a[0],"candidate_route":b[0],"gate":bool(a[3]),"candidate_gate":bool(b[3]),"truth":y.tolist(),
                                "baseline_words":a[2].argmax(1).tolist(),"candidate_words":b[2].argmax(1).tolist(),"probability_delta":canonical.dec(delta),"baseline_work":a[4],"candidate_work":b[4]})
            row["panels"].append({k:canonical.dec(v)if type(v)is float else v for k,v in tot.items()})
        arms.append(row);print("R4 hybrid",i,meta["arm"],[(p["panel"],p["baseline_hits"],p["candidate_hits"],p["baseline_entries"],p["candidate_entries"])for p in row["panels"]],flush=True)
    total={}
    for arm in arms:
        for p in arm["panels"]:
            q=total.setdefault(p["panel"],{})
            for k,v in p.items():
                if k=="panel":continue
                if k=="max_probability_delta":q[k]=max(q.get(k,0.),float(v))
                elif type(v)is str:q[k]=q.get(k,0.)+float(v)
                else:q[k]=q.get(k,0)+v
    passed=bool(len(arms)==22 and all(p["argmax_mismatches"]==p["route_mismatches"]==p["gate_mismatches"]==0 and p["max_probability_delta"]<=EPS for p in total.values()))
    portable_sources=[]
    # Current coordinator pins may differ from historical checkpoint source, so make historical role explicit.
    for p in ["src/axiom_gtc/analytic_transformer_r33.py","src/axiom_gtc/r40_proof_gradient.py","scripts/benchmark_r37_stem_composition.py","scripts/benchmark_r37_stem_learned_composition.py","scripts/benchmark_direction7_causal_stem.py","src/axiom_gtc/r38_dependency_geometry.py"]:
        portable_sources.append({"repository":"psalmprax/axiom-gtc","revision":executed_revision,"path":p,"sha256":verify_source(gtc,executed_revision,p)})
    total={k:{a:canonical.dec(b)if type(b)is float else b for a,b in v.items()}for k,v in total.items()}
    receipt={"passed":passed,"scope":"Actual 22 frozen hybrid arithmetic model arms, exact dependency-cut inference and R12b early routing; no model training, no physical advantage, no natural-language generalization claim",
             "sources":portable_sources,"historical_source_revision":GTC_PIN,"executed_source_revision":executed_revision,"historical_compatible_sources":len(json.loads(PIN_FILE.read_bytes())["source_sha256"]),"archive_sources":archives,"fresh_fixture_sha256":FRESH_SHA,"fresh_tasks":len(panel),"full_grid_certificate_checks":checks,
             "exact_weight_count":len(arms),"unique_weight_count":len({a["identity"]["weight_sha256"]for a in arms}),"exact_archived_kernel_hash_matches":sum(a["archived_byte_match"]for a in arms),
             "archived_numeric_replay_cases":sum(a["archived_cases_replayed"]for a in arms),"max_archived_nll_delta":canonical.dec(max(float(a["archived_nll_max_delta"])for a in arms)),
             "all_actual_model_arms":arms,"totals":total,"learned_weights_changed":False,"universal_superiority_established":False}
    receipt["records_sha256"]=canonical.write(out,"records.json",records)
    canonical.write(out,"study.json",receipt)
    return receipt
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--loop",type=Path,required=True);p.add_argument("--gtc",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    res=run_study({"r4_learning_loop":str(a.loop),"r4_learning_gtc":str(a.gtc),"study_output":str(a.out)})
    print(json.dumps({k:v for k,v in res.items()if k!="all_actual_model_arms"},indent=2))
    if not res["passed"]:raise SystemExit(1)
