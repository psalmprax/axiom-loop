"""AXIOM-NEXUS R2: learned dispatch fed by actual SCIENTIA/APEDP development receipts.

One selected route has max eight anchor attempts. Fixed split portfolios use two
calls with four attempts each, stopping on first APEDP-accepted certificate.
Independent truth is used only for evaluation/DEV labels; never for routing.
"""
from __future__ import annotations
from pathlib import Path
import copy
import hashlib
import gzip
import importlib
import json
import math
import random
import subprocess
import sys
import time
import tempfile
from collections import Counter
import numpy as np
from sklearn.linear_model import LogisticRegression
from scipy.stats import binomtest

P=Path(__file__).parent
PINS={"non-neural-program-search":"e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7","science":"c21bfb37d480104425bac447fd7571a894779f3b"}
DEV_SHA="c8c78b1180cab8a98c66926adc467993313a8116cc6554eaa4b542e152ca516d"
HOLD_SHA="a6a805bd1fa0d3311b5ca5989b33983e5375ac5a5c83ba2ab6d530e677c2ec3b"
ARMS=(("cyclic",101),("cyclic",202),("symmetry",101),("symmetry",202))
MODEL_SEEDS=(11,23,37)
BUDGET=8
F_NAMES=("degree_scaled","missing_frac","complete_row_frac","complete_col_frac",
         "row_missing_max","col_missing_max","row_missing_std","col_missing_std",
         "missing_transpose_asym","observed_transpose_asym","diagonal_missing_frac",
         "cyclic_feasible","symmetry_feasible","cyclic_anchor_density","symmetry_anchor_density")

def jsonize(x):
    if type(x) in (str,int,bool)or x is None:return x
    if isinstance(x,(tuple,list)):return [jsonize(v)for v in x]
    if type(x)is dict:return {str(k):jsonize(v)for k,v in x.items()}
    if isinstance(x,np.integer):return int(x)
    if isinstance(x,np.bool_):return bool(x)
    raise TypeError(f"non-JSON {type(x)}")
def canonical(x):return json.dumps(jsonize(x),sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def write(directory,name,obj):
    data=canonical(obj)+b"\n"; path=Path(directory)/name
    path.write_bytes(data);return hashlib.sha256(data).hexdigest()
def dec(x):return format(float(x),".17g")
def fixture_bytes(name):
    if name not in ("development.json","holdout.json"):raise ValueError("unapproved fixture name")
    return gzip.decompress((P/(name+".gz")).read_bytes())
def sha_file(name):return hashlib.sha256(fixture_bytes(name)).hexdigest()
def load_split(name,sha):
    raw=fixture_bytes(name)
    if hashlib.sha256(raw).hexdigest()!=sha:raise RuntimeError("frozen fixture SHA mismatch")
    d=json.loads(raw)
    if len(d["cases"])!=120 or len({x["case_id"]for x in d["cases"]})!=120:raise RuntimeError("fixture coverage")
    return d

def _git(p,*a):return subprocess.check_output(["git","-C",str(p),*a],stderr=subprocess.DEVNULL)
def modules(repos):
    roots={}
    for slug,pin in PINS.items():
        raw=repos[slug]
        if isinstance(raw,dict):raw=raw["path"]
        p=Path(raw).resolve();roots[slug]=p
        if _git(p,"rev-parse","HEAD").decode().strip()!=pin:raise RuntimeError("wrong pinned stage HEAD "+slug)
    for p in (roots["science"],roots["non-neural-program-search"]/"src"):
        if str(p) not in sys.path:sys.path.insert(0,str(p))
    sources=[]
    def load(slug,name):
        root=roots[slug];rel=("src/"if slug=="non-neural-program-search"else "")+name.replace(".","/")+".py"
        raw=(root/rel).read_bytes()
        if raw!=_git(root,"show",PINS[slug]+":"+rel):raise RuntimeError("uncommitted source "+rel)
        mod=importlib.import_module(name)
        if Path(mod.__file__).resolve()!=(root/rel).resolve():raise RuntimeError("incorrect imported source "+name)
        sources.append({"repository":"psalmprax/"+slug,"revision":PINS[slug],"path":rel,"sha256":hashlib.sha256(raw).hexdigest()})
        return mod
    pr=load("non-neural-program-search","scientia_x.omega_partial_field")
    load("non-neural-program-search","scientia_x.omega_field_isotopy")
    load("non-neural-program-search","scientia_x.omega_field_rectification")
    ap=load("science","apedp_dyn.omega_partial_field_certificate")
    field=load("science","apedp_dyn.omega_field_isotopy_certificate")
    return pr,ap,field,sources

def features(observed):
    n=len(observed)
    if n not in (12,24)or any(len(r)!=n for r in observed):raise ValueError("observation shape")
    miss=np.asarray([[v is None for v in r]for r in observed],dtype=bool)
    rm=miss.sum(axis=1);cm=miss.sum(axis=0);R=int(np.count_nonzero(rm==0));C=int(np.count_nonzero(cm==0))
    pairs=[(i,j)for i in range(n)for j in range(i)if observed[i][j]is not None and observed[j][i]is not None]
    asym=sum(observed[i][j]!=observed[j][i]for i,j in pairs)/max(1,len(pairs))
    return np.asarray([n/24,int(miss.sum())/(n*n),R/n,C/n,float(rm.max())/n,float(cm.max())/n,
        float(rm.std())/n,float(cm.std())/n,float(np.count_nonzero(miss!=miss.T))/(n*n),asym,
        int(np.trace(miss))/n,int(R>=2 and C>=1),int(R>=1 and C>=1),R*(R-1)*C/max(1,n*n*(n-1)),R*C/(n*n)],dtype=float)

def model_features(observed,arm):
    g=features(observed)
    one=np.zeros(len(ARMS));one[arm]=1
    return np.concatenate([g,one,np.outer(one,g).ravel()])

def feasible(observed,arm):
    g=features(observed)
    return bool(g[11]if ARMS[arm][0]=="cyclic"else g[12])

def predict_route(observed,checkpoint):
    """Portable trained dispatch: only observations plus frozen checkpoint enter."""
    if checkpoint.get("schema")!="nexus-r2-field-dispatch/1"or checkpoint.get("feature_names")!=list(F_NAMES):
        raise ValueError("checkpoint schema/features")
    if checkpoint.get("arms")!=[list(x)for x in ARMS]:
        raise ValueError("checkpoint route schema")
    mean=np.asarray([float(x)for x in checkpoint["mean"]])
    scale=np.asarray([float(x)for x in checkpoint["scale"]])
    coef=np.asarray([float(x)for x in checkpoint["coef"]])
    bias=float(checkpoint["intercept"])
    if mean.shape!=coef.shape or scale.shape!=coef.shape or not(np.all(np.isfinite(mean))and np.all(np.isfinite(scale))and np.all(np.isfinite(coef))and math.isfinite(bias))or np.any(scale<=0):
        raise ValueError("checkpoint numerical bounds")
    logits=[float(((model_features(observed,a)-mean)/scale)@coef+bias)for a in range(len(ARMS))]
    allowed=[a for a in range(len(ARMS))if feasible(observed,a)]
    if not allowed:allowed=list(range(len(ARMS)))
    winner=max(allowed,key=lambda a:(logits[a],-a))
    return {"arm":winner,"route":list(ARMS[winner]),"logits":[dec(x)for x in logits],"anchor_budget":BUDGET}

def load_checkpoint(path,expected_sha256):
    """Load a frozen feedback bundle with explicit content commitment."""
    raw=Path(path).read_bytes()
    if type(expected_sha256)is not str or hashlib.sha256(raw).hexdigest()!=expected_sha256:
        raise ValueError("checkpoint content commitment mismatch")
    ck=json.loads(raw)
    if ck.get("locked_holdout_sha256")!=HOLD_SHA or len(ck.get("models",[]))!=len(MODEL_SEEDS):
        raise ValueError("checkpoint bundle metadata")
    if [m.get("seed")for m in ck["models"]]!=list(MODEL_SEEDS) or any(m.get("fit_fixture_sha256")!=DEV_SHA or m.get("fit_split")!="development"for m in ck["models"]):
        raise ValueError("checkpoint split commitment")
    return ck

def dispatch_observed(observed,checkpoint,repos,*,policy="fixed_split_portfolio"):
    """Actual cross-project handoff, with no synthetic truth/holdout labels.

    Default is the independently measured fixed portfolio, not the failed learned
    claimant. A learned model may be requested experimentally; every route still
    goes through APEDP before returning a certificate.
    """
    g=features(observed)
    if any(v is not None and (type(v)is not int or not 0<=v<1<<len(observed))for r in observed for v in r):
        raise ValueError("observed field word")
    pr,ap,field,sources=modules(repos)
    baseline=checkpoint["baseline"]
    if policy=="fixed_split_portfolio":
        order=baseline["portfolio_order"]
        if len(order)!=2 or ARMS[order[0]][0]==ARMS[order[1]][0]:raise ValueError("portfolio route order")
        plan=[(a,4)for a in order]
    elif policy=="heuristic":
        plan=[(heuristic_arm(observed,baseline),8)]
    elif policy.startswith("learned_seed"):
        seed=int(policy.removeprefix("learned_seed"))
        model=next((m for m in checkpoint["models"]if m["seed"]==seed),None)
        if model is None:raise ValueError("unknown learned checkpoint")
        plan=[(predict_route(observed,model)["arm"],8)]
    else:
        raise ValueError("unsupported route policy")
    receipts=[];total=0
    for arm,budget in plan:
        method,seed=ARMS[arm]
        candidate=pr.complete(observed,attempts=budget,max_edits=0,seed=seed)if method=="cyclic"else pr.complete_symmetry(observed,attempts=budget,seed=seed)
        attempts=candidate.get("attempts")
        if type(attempts)is not int or not 0<=attempts<=budget:raise RuntimeError("attempt budget exceeded")
        total+=attempts;error=None;verified=None
        if candidate.get("status")=="CANDIDATE_COMPLETION":
            try:verified=ap.verify_completion(observed,candidate,0)
            except ValueError as exc:error=str(exc)
        else:error=candidate.get("status","no proposal")
        receipts.append({"route":list(ARMS[arm]),"arm":arm,"budget":budget,"attempts":attempts,
                         "proposal_sha256":digest(candidate),"status":"certified"if verified is not None else "refused","error":error})
        if verified is not None:
            if verified["observed_edits"]!=0 or verified["basis_pairs"]!=len(observed)**2:
                raise RuntimeError("invalid verifier receipt")
            return {"status":"certified","policy":policy,"observed_sha256":digest(observed),"attempts":total,"calls":len(receipts),
                    "route_receipts":receipts,"candidate":jsonize(candidate),"verification":jsonize(verified),"sources":sources,
                    "scope":"Exact field model and observed constraints certified; no claim about unseen truth without separate holdout"}
    return {"status":"refused","policy":policy,"observed_sha256":digest(observed),"attempts":total,"calls":len(receipts),
            "route_receipts":receipts,"sources":sources}

def call_arm(case,arm,budget,pr,ap,field):
    method,seed=ARMS[arm];O=case["observed"];n=case["degree"]
    start=time.perf_counter_ns()
    proposal=pr.complete(O,attempts=budget,max_edits=0,seed=seed)if method=="cyclic"else pr.complete_symmetry(O,attempts=budget,seed=seed)
    proposal_ns=time.perf_counter_ns()-start
    attempts=proposal.get("attempts")
    if type(attempts)is not int or not 0<=attempts<=budget:raise RuntimeError("proposer exceeded anchor-attempt budget")
    accepted=False;qualified=False;truth_pass=False;pair_pass=False;basis_pairs=0;reason=None
    start=time.perf_counter_ns()
    if proposal.get("status")=="CANDIDATE_COMPLETION":
        try:
            v=ap.verify_completion(O,proposal,0)
            accepted=v["basis_pairs"]==n*n and v["observed_edits"]==0
            basis_pairs=v["basis_pairs"]
            truth_pass=v["tensor"]==case["truth"]
            cert=proposal["certificate"]
            pair_pass=all(field.apply(cert["poly_to_out"],field.product(
                field.apply(cert["left_to_poly"],a),field.apply(cert["right_to_poly"],b),cert["polynomial"]))==z
                for a,b,z in case["pairs"])
            qualified=accepted and truth_pass and pair_pass
            if not qualified:reason="independent hidden truth or pair check"
        except ValueError as exc:
            reason=str(exc)
    else:
        reason=proposal.get("status","missing proposer status")
    verification_ns=time.perf_counter_ns()-start
    row={"arm":arm,"route":list(ARMS[arm]),"budget":budget,"attempts":attempts,"proposal_status":proposal.get("status"),
         "proposal_sha256":digest(proposal),"certificate_accepted":accepted,"truth_pass":truth_pass,"pair_pass":pair_pass,
         "qualified":qualified,"basis_pairs":basis_pairs,"reason":reason,
         "proposal_ns":proposal_ns,"verification_ns":verification_ns}
    return row,proposal

def evaluate(cases,pr,ap,field):
    result=[];tamper=None
    for case in cases:
        row={"case_id":case["case_id"],"family":case["family"],"degree":case["degree"],"observed_sha256":digest(case["observed"]),
             "truth_sha256":digest(case["truth"]),"pair_commitment":digest(case["pairs"]),"routes8":[],"routes4":[]}
        for budget in (8,4):
            for arm in range(len(ARMS)):
                rec,proposal=call_arm(case,arm,budget,pr,ap,field)
                row["routes"+str(budget)].append(rec)
                if tamper is None and rec["qualified"]:
                    modified=copy.deepcopy(proposal)
                    i,j=next((i,j)for i,r in enumerate(case["observed"])for j,x in enumerate(r)if x is not None)
                    old=case["observed"][i][j]
                    modified["edits"]=[[i,j,old,old^1]]
                    try:ap.verify_completion(case["observed"],modified,0)
                    except ValueError as exc:
                        tamper={"case_id":case["case_id"],"untampered":jsonize(proposal),"tampered":jsonize(modified),
                                "error":str(exc),"passed":str(exc)=="observed residual"}
                    else:tamper={"case_id":case["case_id"],"passed":False,"error":"accepted tamper"}
        result.append(row)
    if tamper is None:raise RuntimeError("no positive certificate to exercise tamper control")
    return result,tamper

def single_outcome(row,arm):
    r=row["routes8"][arm]
    return {"qualified":r["qualified"],"certificate_accepted":r["certificate_accepted"],"attempts":r["attempts"],
            "calls":1,"elapsed_ns":r["proposal_ns"]+r["verification_ns"],"route":arm}

def portfolio_outcome(row,order):
    # Do not use hidden truth for fallback. Stop once the independent certificate accepts.
    attempts=0;ns=0
    for a in order:
        r=row["routes4"][a];attempts+=r["attempts"];ns+=r["proposal_ns"]+r["verification_ns"]
        if r["certificate_accepted"]:
            return {"qualified":r["qualified"],"certificate_accepted":True,"attempts":attempts,"calls":order.index(a)+1,"elapsed_ns":ns,"route":a}
    return {"qualified":False,"certificate_accepted":False,"attempts":attempts,"calls":2,"elapsed_ns":ns,"route":order[-1]}

def choice_stats(rows,arms):
    return sum(single_outcome(r,a)["qualified"]for r,a in zip(rows,arms))

def baseline_fit(dev,rows):
    qual=[sum(r["routes8"][a]["qualified"]for r in rows)for a in range(4)]
    best=max(range(4),key=lambda a:(qual[a],-a))
    method_best={m:max((a for a in range(4)if ARMS[a][0]==m),key=lambda a:(qual[a],-a))for m in ("cyclic","symmetry")}
    orders=[(a,b)for a in range(4)for b in range(4)if ARMS[a][0]!=ARMS[b][0]]
    best_order=max(orders,key=lambda o:(sum(portfolio_outcome(r,list(o))["qualified"]for r in rows),tuple(-a for a in o)))
    return {"dev_qualified_per_route":qual,"static_best":best,"method_best":method_best,"portfolio_order":list(best_order)}

def heuristic_arm(observed,baseline):
    # Conservative structural rule: symmetry when no cyclic anchors; otherwise cyclic.
    if not feasible(observed,0) and feasible(observed,2):return baseline["method_best"]["symmetry"]
    return baseline["method_best"]["cyclic"]

def feasible_static(observed,baseline):
    allowed=[a for a in range(4)if feasible(observed,a)]
    if not allowed:return baseline["static_best"]
    return max(allowed,key=lambda a:(baseline["dev_qualified_per_route"][a],-a))

def fit_models(dev,rows,baseline):
    X=np.asarray([model_features(c["observed"],a)for c in dev for a in range(4)])
    y=np.asarray([int(r["routes8"][a]["qualified"])for r in rows for a in range(4)])
    if len(set(y.tolist()))!=2:raise RuntimeError("training requires both outcomes")
    result=[]
    for seed in MODEL_SEEDS:
        rng=np.random.default_rng(seed)
        cases=rng.integers(0,len(dev),size=len(dev))
        ids=np.asarray([4*int(i)+a for i in cases for a in range(4)],dtype=int)
        Xb=X[ids];yb=y[ids]
        mean=Xb.mean(axis=0);scale=Xb.std(axis=0);scale[scale==0]=1
        model=LogisticRegression(C=1.0,solver="lbfgs",max_iter=1000,random_state=seed)
        model.fit((Xb-mean)/scale,yb)
        ck={"schema":"nexus-r2-field-dispatch/1","seed":seed,"arms":[list(a)for a in ARMS],"feature_names":list(F_NAMES),
            "mean":[dec(x)for x in mean],"scale":[dec(x)for x in scale],"coef":[dec(x)for x in model.coef_[0]],
            "intercept":dec(model.intercept_[0]),"C":"1","solver":"lbfgs","anchor_budget":BUDGET,
            "fit_split":"development","fit_fixture_sha256":DEV_SHA,"bootstrap_case_indices":[int(x)for x in cases],
            "train_cases":len(dev),"train_labels":len(y),"train_positive_labels":int(y.sum()),
            "bootstrap_positive_labels":int(yb.sum())}
        # Portable checkpoint inference must reproduce the fitted model's logits and decisions.
        for c in dev:
            pred=predict_route(c["observed"],ck)
            direct=model.decision_function((np.asarray([model_features(c["observed"],a)for a in range(4)])-mean)/scale)
            if not np.allclose([float(x)for x in pred["logits"]],direct,rtol=0,atol=1e-12):
                raise RuntimeError("checkpoint inference drift")
        result.append(ck)
    return result

def metric(cases,rows,outcomes):
    if len(cases)!=len(outcomes):raise RuntimeError("coverage")
    if any(v["attempts"]>BUDGET for v in outcomes):raise RuntimeError("policy exceeded matched budget")
    fam={}
    for c,r,o in zip(cases,rows,outcomes):
        v=fam.setdefault(c["family"],{"cases":0,"qualified":0,"certificate_accepted":0,"oracle_feasible":0})
        v["cases"]+=1;v["qualified"]+=int(o["qualified"]);v["certificate_accepted"]+=int(o["certificate_accepted"])
        v["oracle_feasible"]+=int(any(a["qualified"]for a in r["routes8"]))
    return {"cases":len(cases),"qualified":sum(v["qualified"]for v in outcomes),
            "certificate_accepted":sum(v["certificate_accepted"]for v in outcomes),"attempts":sum(v["attempts"]for v in outcomes),
            "calls":sum(v["calls"]for v in outcomes),"elapsed_ns_descriptive":sum(v["elapsed_ns"]for v in outcomes),
            "family":fam}

def compare(a,b):
    wins=sum(x["qualified"]and not y["qualified"]for x,y in zip(a,b))
    losses=sum(y["qualified"]and not x["qualified"]for x,y in zip(a,b))
    # Paired one-sided exact binomial on discordant cases; descriptive primary-seed test.
    p=binomtest(wins,wins+losses,0.5,alternative="greater").pvalue if wins+losses else 1.0
    return {"wins":wins,"losses":losses,"net":wins-losses,"p_value":dec(p)}

def _policy_outcomes(cases,rows,baseline,checkpoints):
    plans={
        "static": [baseline["static_best"]]*len(cases),
        "feasible_static":[feasible_static(c["observed"],baseline)for c in cases],
        "heuristic":[heuristic_arm(c["observed"],baseline)for c in cases],
        **{f"learned_seed{ck['seed']}":[predict_route(c["observed"],ck)["arm"]for c in cases]for ck in checkpoints},
    }
    out={k:[single_outcome(r,a)for r,a in zip(rows,ar)]for k,ar in plans.items()}
    out["fixed_split_portfolio"]=[portfolio_outcome(r,baseline["portfolio_order"])for r in rows]
    return plans,out

def _semantic(rows):
    # Timing is measured but not part of reproducible label identity.
    return [{**{k:v for k,v in r.items()if k not in ("routes8","routes4")},
             **{k:[{a:b for a,b in q.items()if a not in ("proposal_ns","verification_ns")}for q in r[k]]for k in ("routes8","routes4")}}for r in rows]

def run_study(repos:dict)->dict:
    # Installed fixtures/sources are immutable. Never write into their directory.
    output=Path(repos["study_output"]).resolve()if repos.get("study_output")else Path(tempfile.mkdtemp(prefix="axiom-nexus-r2-learning-")).resolve()
    if output==P.resolve()or P.resolve()in output.parents:
        raise ValueError("study_output must be outside protected learning module")
    output.mkdir(parents=True,exist_ok=True)
    pr,ap,field,sources=modules(repos)
    # Strictly load, evaluate, train, fit/serialize checkpoint on development BEFORE loading holdout.
    dev=load_split("development.json",DEV_SHA);dc=dev["cases"]
    drows,dtamper=evaluate(dc,pr,ap,field)
    dev_receipt={"fixture_sha256":DEV_SHA,"rows":drows,"semantic_sha256":digest(_semantic(drows)),"tamper_control":dtamper}
    dsha=write(output,"development-receipt.json",dev_receipt)
    bas=baseline_fit(dc,drows)
    checkpoints=fit_models(dc,drows,bas)
    dplans,dout=_policy_outcomes(dc,drows,bas,checkpoints)
    dmetrics={k:metric(dc,drows,v)for k,v in dout.items()}
    static_names=("static","feasible_static","heuristic","fixed_split_portfolio")
    strongest=max(static_names,key=lambda k:(dmetrics[k]["qualified"],-dmetrics[k]["attempts"],k))
    cp_hash=write(output,"checkpoint.json",{"models":checkpoints,"baseline":bas,"strongest_comparator_selected_on_development":strongest,
                                    "development_semantic_sha256":dev_receipt["semantic_sha256"],"locked_holdout_sha256":HOLD_SHA})
    # Holdout labels are not consulted until decisions are frozen. Only observed rows enter prediction.
    hold=load_split("holdout.json",HOLD_SHA);hc=hold["cases"]
    if set(dev["families"])&set(hold["families"])or {digest(c["observed"])for c in dc}&{digest(c["observed"])for c in hc}:
        raise RuntimeError("development/structural holdout leakage")
    plans={"static":[bas["static_best"]]*len(hc),
           "feasible_static":[feasible_static(c["observed"],bas)for c in hc],
           "heuristic":[heuristic_arm(c["observed"],bas)for c in hc],
           **{f"learned_seed{ck['seed']}":[predict_route(c["observed"],ck)["arm"]for c in hc]for ck in checkpoints}}
    plan_sha=write(output,"holdout-route-plan.json",{"checkpoint_sha256":cp_hash,"fixture_sha256":HOLD_SHA,
        "observed_sha256":[digest(c["observed"])for c in hc],"route_plans":plans,"portfolio_order":bas["portfolio_order"]})
    hrows,htamper=evaluate(hc,pr,ap,field)
    outcomes={k:[single_outcome(r,a)for r,a in zip(hrows,ar)]for k,ar in plans.items()}
    outcomes["fixed_split_portfolio"]=[portfolio_outcome(r,bas["portfolio_order"])for r in hrows]
    hmetrics={k:metric(hc,hrows,v)for k,v in outcomes.items()}
    contrasts={k:compare(v,outcomes[strongest])for k,v in outcomes.items()if k.startswith("learned_")}
    all_seed_improve=all(x["net"]>0 for x in contrasts.values())
    # Preregistered narrow criterion: all seeds positive and primary seed p<0.05 against the DEV-selected comparator.
    scoped_improvement=all_seed_improve and float(contrasts["learned_seed11"]["p_value"])<0.05
    # More conservative universal comparison: do not claim superiority if any disclosed strong baseline beats any learned seed.
    beats_all=all(hmetrics[k]["qualified"]>=max(hmetrics[b]["qualified"]for b in static_names)for k in contrasts)
    strictly_beats_all=all(hmetrics[k]["qualified"]>max(hmetrics[b]["qualified"]for b in static_names)for k in contrasts)
    negative_ids={c["case_id"]for c in hc if c["family"] in ("hold_corrupt","hold_no_anchor")}
    negative_qualified=sum(r["qualified"]for c,o in zip(hc,hrows)if c["case_id"]in negative_ids for r in o["routes8"]+o["routes4"])
    receipt={"fixture_sha256":HOLD_SHA,"checkpoint_sha256":cp_hash,"route_plan_sha256":plan_sha,"rows":hrows,
             "semantic_sha256":digest(_semantic(hrows)),"tamper_control":htamper,"metrics":hmetrics,"contrasts":contrasts}
    hsha=write(output,"holdout-receipt.json",receipt)
    passed=bool(dtamper["passed"]and htamper["passed"]and negative_qualified==0)
    out={"passed":passed,"scope":"Bounded learned field-completion route dispatch; actual SCIENTIA-X proposals and independent APEDP exact feedback; 120 DEV and 120 structurally held-out synthetic cases",
         "sources":sources,"artifact_directory":"study_output","fixture_hashes":{"development":DEV_SHA,"holdout":HOLD_SHA},"artifacts":{"development_receipt":dsha,"checkpoint":cp_hash,"holdout_route_plan":plan_sha,"holdout_receipt":hsha},
         "protocol":{"arms":[list(a)for a in ARMS],"feature_names":list(F_NAMES),"anchor_budget":BUDGET,"single_calls":1,
                     "split_portfolio_calls_at_most":2,"split_portfolio_attempts_per_call":4,"models":list(MODEL_SEEDS),
                     "train_case_count":len(dc),"holdout_case_count":len(hc),"dev_families":dev["families"],"holdout_families":hold["families"],
                     "development_label_count":len(dc)*4,"all_actual_proposal_calls":(len(dc)+len(hc))*8,
                     "positive_label_rule":"APEDP exact completion + hidden truth + independent frozen field pairs",
                     "holdout_labels_used_for_training":False,"train_holdout_observation_overlap":0},
         "development_metrics":dmetrics,"holdout_metrics":hmetrics,"strongest_comparator_selected_on_development":strongest,
         "paired_contrasts":contrasts,"all_seed_positive":all_seed_improve,
         "scoped_improvement_established":scoped_improvement,"beats_or_ties_all_disclosed_baselines":beats_all,
         "strictly_beats_all_disclosed_baselines":strictly_beats_all,
         "universal_superiority_established":False,
         "negative_controls":{"development_certificate_tamper":dtamper["passed"],"holdout_certificate_tamper":htamper["passed"],
                              "holdout_corrupt_or_no_anchor_cases":len(negative_ids),"negative_route_qualifications":negative_qualified},
         "model_checkpoints":checkpoints,"timing_scope":"Measured local proposal+verification wall time; equal anchor-attempt budgets, not equal CPU instructions; not a benchmark speed claim"}
    write(output,"study.json",out)
    return out

if __name__=="__main__":
    root=P.parent/"repositories"
    args={k:str(root/k)for k in PINS}
    if len(sys.argv)>1:args["study_output"]=sys.argv[1]
    result=run_study(args)
    print(json.dumps({k:v for k,v in result.items()if k not in ("model_checkpoints","sources")},indent=2))
    if not result["passed"]:raise SystemExit(1)
