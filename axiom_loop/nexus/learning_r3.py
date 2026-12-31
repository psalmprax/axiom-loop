"""R3: coordinate-covariant field routing with matched budgets and independent APEDP verification.

The GF(2^n) output map is bilinear. Transposition swaps the two input maps,
not the output map; this enables the cyclic search when intact columns outnumber
intact rows. All accepted maps are checked against the *original* observations.
"""
from __future__ import annotations
from pathlib import Path
import copy,itertools,json,math,hashlib,time,argparse
import numpy as np
from sklearn.linear_model import LogisticRegression
from . import learning as r2
from . import learning_r3_fixtures as fixtures

P=Path(__file__).parent
LOCK={"development":"dc3f9911371014a2a5763c6c92cf7668f5e8174fb62217432e4cf605189b1e90",
      "structural_holdout":"ba071218c15f4a07c73957c339827486979bb15b561a1dfd6f090d7487e6f87a"}
# Old arms retain their exact IDs and seeds. Two transposed cyclic arms are new.
ARMS=(("cyclic",101,False),("cyclic",202,False),("symmetry",101,False),
      ("symmetry",202,False),("cyclic",101,True),("cyclic",202,True))
BUDGETS=(1,4,7,8)

def transpose(O):return [list(r) for r in zip(*O)]

def validate_observations(O):
    n=len(O)
    if n not in (12,24) or any(len(r)!=n or any(v is not None and (type(v)is not int or not 0<=v<1<<n)for v in r)for r in O):
        raise ValueError("invalid observed field words")

def anchor_count(O,arm):
    method,seed,t=ARMS[arm]
    if t:O=transpose(O)
    nr=sum(all(x is not None for x in row)for row in O)
    nc=sum(all(x is not None for x in row)for row in transpose(O))
    return nr*nc*(nr-1) if method=="cyclic" else nr*nc

def route(O,arm,budget,pr,ap):
    validate_observations(O)
    if not 0<=arm<len(ARMS) or budget not in BUDGETS:raise ValueError("route")
    method,seed,t=ARMS[arm];V=transpose(O) if t else O
    start=time.perf_counter_ns()
    rec=pr.complete(V,attempts=budget,max_edits=0,seed=seed)if method=="cyclic"else pr.complete_symmetry(V,attempts=budget,seed=seed)
    if not 0<=rec["attempts"]<=budget:raise RuntimeError("anchor budget")
    cand=copy.deepcopy(rec);v=None;reason=None
    if cand["status"]=="CANDIDATE_COMPLETION":
        if t:
            c=cand["certificate"];c["left_to_poly"],c["right_to_poly"]=c["right_to_poly"],c["left_to_poly"]
            cand["edits"]=[(j,i,a,b)for i,j,a,b in cand["edits"]]
            if "anchors"in cand: cand["transposed_source_anchors"]=cand.pop("anchors")
            cand["transport"]="swap_input_maps"
        try:
            v=ap.verify_completion(O,cand,0)
            if v["observed_edits"]!=0 or v["basis_pairs"]!=len(O)**2:raise RuntimeError("invalid verifier receipt")
        except ValueError as exc:reason=str(exc)
    else:reason=cand["status"]
    return cand,v,{"attempts":rec["attempts"],"accepted":v is not None,"reason":reason,
                   "proposal_sha256":r2.digest(cand),"elapsed_ns":time.perf_counter_ns()-start}

def actual_row(case,arm,budget,pr,ap,field):
    p,v,m=route(case["observed"],arm,budget,pr,ap)
    truth=bool(v is not None and v["tensor"]==case["truth"])
    c=p.get("certificate")
    pairs=bool(v is not None and all(field.apply(c["poly_to_out"],field.product(
        field.apply(c["left_to_poly"],a),field.apply(c["right_to_poly"],b),c["polynomial"]))==z for a,b,z in case["pairs"]))
    m.update(qualified=truth and pairs,truth=truth,pairs=pairs)
    return m

def key(a,b):return f"{a}:{b}"

def evaluate(cases,pr,ap,field):
    return [{"case_id":c["case_id"],"routes":{key(a,b):actual_row(c,a,b,pr,ap,field)
        for a,b in itertools.product(range(len(ARMS)),BUDGETS)}}for c in cases]

def features(O,a,b):
    method,seed,t=ARMS[a];V=transpose(O)if t else O
    g=r2.features(V)
    # Share parameters across original and transposed cyclic; no split/family labels.
    count=anchor_count(O,a);n=len(O)
    return np.concatenate([g,[int(method=="symmetry"),int(seed==202),b/8,min(count,b)/b,
                            math.log1p(count)/math.log1p(n**3)],g*int(method=="symmetry")])

def plans(O,allow_empty=True):
    allowed=[a for a in range(len(ARMS))if anchor_count(O,a)>0]
    if not allowed:return [()]if allow_empty else []
    # Route diversity by method or orientation; distinct seed within same method/orientation
    # not considered an independent fallback.
    return ([((a,8),)for a in allowed]+[
        ((a,b),(c,8-b))for a in allowed for c in allowed if (ARMS[a][0],ARMS[a][2])!=(ARMS[c][0],ARMS[c][2])for b in (1,4)])

def outcome(row,plan):
    result={"attempts":0,"calls":0,"qualified":False,"accepted":False,"elapsed_ns":0}
    for a,b in plan:
        r=row["routes"][key(a,b)]
        result["attempts"]+=r["attempts"];result["calls"]+=1;result["elapsed_ns"]+=r["elapsed_ns"]
        if r["accepted"]:result.update(accepted=True,qualified=r["qualified"]);break
    if result["attempts"]>8 or result["calls"]>2:raise RuntimeError("policy budget")
    return result

def structural(O):
    """Choose feasible cyclic orientation by structural candidate count, else symmetry."""
    allowed=[a for a in range(len(ARMS))if anchor_count(O,a)>0]
    if not allowed:return ()
    a=max(allowed,key=lambda a:(ARMS[a][0]=="cyclic",anchor_count(O,a),-a))
    return ((a,8),)

def structural_early(O):
    """One anchor then independent category fallback. No learned score needed."""
    p=structural(O)
    if not p:return p
    a=p[0][0]
    possible=[c for c in range(len(ARMS))if anchor_count(O,c)>0 and (ARMS[c][0],ARMS[c][2])!=(ARMS[a][0],ARMS[a][2])]
    if not possible:return p
    c=max(possible,key=lambda i:(ARMS[i][0]=="cyclic",anchor_count(O,i),-i))
    return ((a,1),(c,7))

def fit_model(dev,rows):
    X=[];y=[]
    for c,r in zip(dev,rows):
        O=c["observed"]
        for a,b in itertools.product(range(len(ARMS)),BUDGETS):
            if anchor_count(O,a)>0:
                X.append(features(O,a,b));y.append(int(r["routes"][key(a,b)]["qualified"]))
    X=np.asarray(X);y=np.asarray(y)
    mean=X.mean(0);sd=X.std(0);sd[sd==0]=1
    model=LogisticRegression(C=.25,solver="lbfgs",max_iter=1000,random_state=20261231).fit((X-mean)/sd,y)
    ck={"mean":[r2.dec(x)for x in mean],"scale":[r2.dec(x)for x in sd],
        "coef":[r2.dec(x)for x in model.coef_[0]],"bias":r2.dec(model.intercept_[0]),
        "fit_fixture_sha256":LOCK["development"],"labels":len(y),"positives":int(y.sum())}
    return ck

def predicted(ck,O,a,b):
    x=features(O,a,b);m=np.asarray([float(v)for v in ck["mean"]]);s=np.asarray([float(v)for v in ck["scale"]]);w=np.asarray([float(v)for v in ck["coef"]])
    z=float(((x-m)/s)@w+float(ck["bias"]))
    return 1/(1+math.exp(-max(-60,min(60,z))))

def learned(O,ck,penalty):
    options=plans(O)
    def score(p):
        q=0.;cost=0.
        for a,b in p:
            cost+=(1-q)*min(anchor_count(O,a),b)
            q+=(1-q)*predicted(ck,O,a,b)
        return (q-penalty*cost/8,-len(p),tuple((-a,b)for a,b in p))
    return max(options,key=score)

def learned_single(O,ck):
    options=[p for p in plans(O)if len(p)<=1]
    return max(options,key=lambda p:(predicted(ck,O,*p[0])if p else 0,tuple(-a for a,b in p)))

def stats(cases,rows,out):
    d={"cases":len(cases),"qualified":0,"wrong_certificates":0,"attempts":0,"calls":0,"negative_qualifications":0,"elapsed_ns_descriptive":0,"family":{}}
    for c,o in zip(cases,out):
        f=d["family"].setdefault(c["family"],{"cases":0,"qualified":0,"wrong_certificates":0,"attempts":0,"calls":0})
        for dest in (d,f):
            if dest is f:dest["cases"]+=1
            dest["qualified"]+=int(o["qualified"]);dest["wrong_certificates"]+=int(o["accepted"]and not o["qualified"])
            for k in ("attempts","calls"):dest[k]+=o[k]
        d["negative_qualifications"]+=int(o["qualified"]and(bool(c["corrupted"])or c["family"]=="no_complete_row"))
        d["elapsed_ns_descriptive"]+=o["elapsed_ns"]
    return d

def freeze(split,out):
    d=fixtures.make_split(split);raw=fixtures.canon(d)
    if hashlib.sha256(raw).hexdigest()!=LOCK[split]:raise RuntimeError("fixture commitment mismatch")
    (out/(split+".json")).write_bytes(raw)
    return d

def load_checkpoint(path,expected_sha256):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected_sha256:raise ValueError("checkpoint content commitment mismatch")
    model=json.loads(raw)
    if model.get("schema")!="nexus-r3-covariant-dispatch/1" or model.get("fit_fixture_sha256")!=LOCK["development"] or model.get("locked_holdout_sha256")!=LOCK["structural_holdout"]:
        raise ValueError("checkpoint metadata")
    size=35  # 15 orientation features + 5 method/budget features + 15 interactions
    arrays=[np.asarray([float(x)for x in model[k]])for k in ("mean","scale","coef")]
    if any(v.shape!=(size,)or not np.all(np.isfinite(v))for v in arrays)or np.any(arrays[1]<=0)or not math.isfinite(float(model["bias"])) or not 0<=float(model["penalty"])<=1:
        raise ValueError("checkpoint numerical bounds")
    return model

def dispatch_observed(O,model,repos,*,policy):
    """Actual route execution; no truth/holdout labels. All calls budgeted and verified."""
    validate_observations(O)
    if model["fit_fixture_sha256"]!=LOCK["development"]:raise ValueError("checkpoint provenance")
    pr,ap,field,sources=r2.modules(repos)
    if policy=="learned_portfolio":p=learned(O,model,float(model["penalty"]))
    elif policy=="learned_single":p=learned_single(O,model)
    elif policy=="structural":p=structural(O)
    elif policy=="structural_early":p=structural_early(O)
    else:raise ValueError("policy")
    receipts=[]
    for a,b in p:
        candidate,v,r=route(O,a,b,pr,ap);receipts.append({"arm":a,"budget":b,**r})
        if v is not None:return {"status":"certified","candidate":candidate,"verification":v,"route_receipts":receipts,
            "attempts":sum(x["attempts"]for x in receipts),"calls":len(receipts),"sources":sources}
    return {"status":"refused","route_receipts":receipts,"attempts":sum(x["attempts"]for x in receipts),"calls":len(receipts),"sources":sources}

def run_study(repos):
    out=Path(repos["study_output"]).resolve()
    if P.resolve()in out.parents or out==P.resolve():raise ValueError("protected output")
    out.mkdir(parents=True,exist_ok=True)
    # Freeze and commit both independent panels before labels/training.
    d=freeze("development",out);h=freeze("structural_holdout",out);dc=d["cases"];hc=h["cases"]
    if {r2.digest(c["observed"])for c in dc}&{r2.digest(c["observed"])for c in hc}:raise RuntimeError("overlap")
    pr,ap,field,sources=r2.modules(repos)
    # Recover R2 baseline from its actual old DEV, not from either R3 panel.
    old=r2.load_split("development.json",r2.DEV_SHA)["cases"]
    oldrows,tamper=r2.evaluate(old,pr,ap,field);base=r2.baseline_fit(old,oldrows)
    oldmodel=r2.fit_models(old,oldrows,base)[0]
    dr=evaluate(dc,pr,ap,field)
    model=fit_model(dc,dr)
    # Hyperparameter only selected on development and frozen.
    penalties=(0,.03,.08,.15,.25)
    dev_conf=[]
    for p in penalties:
        z=[outcome(r,learned(c["observed"],model,p))for c,r in zip(dc,dr)]
        dev_conf.append({"penalty":r2.dec(p),"qualified":sum(o["qualified"]for o in z),"attempts":sum(o["attempts"]for o in z),
                         "wrong":sum(o["accepted"]and not o["qualified"]for o in z)})
    selected=max(dev_conf,key=lambda d:(-d["wrong"],d["qualified"],-d["attempts"],float(d["penalty"])))
    model.update(schema="nexus-r3-covariant-dispatch/1",penalty=selected["penalty"],selection=dev_conf,locked_holdout_sha256=LOCK["structural_holdout"])
    cp=r2.write(out,"checkpoint.json",model)
    # Plan commitment precedes any holdout route execution.
    def policy_plans(c):
        O=c["observed"]
        return {"r2_static":((base["static_best"],8),),"r2_heuristic":((r2.heuristic_arm(O,base),8),),
                "r2_fixed":tuple((a,4)for a in base["portfolio_order"]),
                "r2_learned":((r2.predict_route(O,oldmodel)["arm"],8),),
                "r3_structural":structural(O),"r3_structural_early":structural_early(O),
                "r3_learned_single":learned_single(O,model),
                "r3_learned_portfolio":learned(O,model,float(model["penalty"]))}
    hp=[policy_plans(c)for c in hc]
    plan_sha=r2.write(out,"holdout-route-plan.json",{"checkpoint_sha256":cp,"fixture_sha256":LOCK["structural_holdout"],"plans":hp})
    hr=evaluate(hc,pr,ap,field)
    metrics={name:stats(hc,hr,[outcome(r,p[name])for r,p in zip(hr,hp)])for name in hp[0]}
    # Upper bound under same budget, ex-post hidden outcomes; diagnostic, never deployment.
    oracle=[max((outcome(r,p)for p in plans(c["observed"])),key=lambda o:(o["qualified"],not o["accepted"],-o["attempts"]))for c,r in zip(hc,hr)]
    metrics["r3_oracle"]=stats(hc,hr,oracle)
    # Independent actual entrypoint replay on every case for the two strongest deployable policies.
    direct={"r3_structural_early":"structural_early","r3_learned_portfolio":"learned_portfolio"}
    replay={}
    for name,p in direct.items():
        bad=0;direct_attempts=0;direct_calls=0
        for c,r,pmap in zip(hc,hr,hp):
            z=dispatch_observed(c["observed"],model,repos,policy=p);q=z["status"]=="certified"and z["verification"]["tensor"]==c["truth"]
            exp=outcome(r,pmap[name]);bad+=int(q!=exp["qualified"]or z["attempts"]!=exp["attempts"]or z["calls"]!=exp["calls"])
            direct_attempts+=z["attempts"];direct_calls+=z["calls"]
        replay[name]={"cases":len(hc),"mismatches":bad,"attempts":direct_attempts,"calls":direct_calls}
    # Negative transport control: transpose a genuine source certificate correctly/incorrectly.
    candidates=[c for c in hc if c["family"]=="striped_columns"and any(r["qualified"]for r in hr[hc.index(c)]["routes"].values())]
    controls=[];symmetric_controls=[];asymmetry_checks=0
    for c in candidates:
        for a in (4,5):
            p,v,r=route(c["observed"],a,8,pr,ap)
            if v is None or v["tensor"]!=c["truth"]:continue
            bad=copy.deepcopy(p);q=bad["certificate"];q["left_to_poly"],q["right_to_poly"]=q["right_to_poly"],q["left_to_poly"]
            # A second swap is invalid only if the original observations distinguish the
            # two axes. A shared-input symmetric field must accept both orientations,
            # even if a multiplicative gauge makes the stored input maps unequal.
            asymmetric=any(c["observed"][i][j] is not None and c["observed"][i][j]!=c["truth"][j][i]
                           for i in range(c["degree"])for j in range(c["degree"]))
            expected_symmetric=c["truth"]==transpose(c["truth"])
            if not asymmetric and not expected_symmetric:continue  # insufficient observed witness
            try: vv=ap.verify_completion(c["observed"],bad,0)
            except ValueError: accepted=False
            else:accepted=True
            if asymmetric:
                controls.append(not accepted);asymmetry_checks+=1
            else:
                symmetric_controls.append(accepted and vv["tensor"]==c["truth"])
            break
    no_wrong=all(not m["wrong_certificates"]and not m["negative_qualifications"]for m in metrics.values())
    # Promote only strict paired quality+cost improvement over *both* R2 fixed and structural.
    lm=metrics["r3_learned_portfolio"];rb=metrics["r2_fixed"];sb=metrics["r3_structural_early"]
    promoted=bool(no_wrong and all(lm["qualified"]>=m["qualified"]and lm["attempts"]<=m["attempts"]and lm["calls"]<=m["calls"]for m in (rb,sb))
                  and (lm["qualified"]>sb["qualified"]or lm["attempts"]<sb["attempts"]or lm["calls"]<sb["calls"]))
    passed=bool(no_wrong and controls and all(controls)and symmetric_controls and all(symmetric_controls)and all(not x["mismatches"]for x in replay.values())and tamper["passed"])
    receipt={"passed":passed,"scope":"Field completion route generalization; not neural language model training or a quantum simulation advantage",
             "sources":sources,"fixture_sha256":LOCK,"checkpoint_sha256":cp,"plan_sha256":plan_sha,
             "old_r2_baseline":base,"dev_cases":len(dc),"holdout_cases":len(hc),"actual_screening_calls":(len(dc)+len(hc))*len(ARMS)*len(BUDGETS)+len(old)*8,
             "metrics":metrics,"selected_model":model,"entrypoint_replay":replay,"transport_negative_controls":len(controls),"transport_rejected":sum(controls),"symmetric_transport_controls":len(symmetric_controls),"symmetric_transport_accepted":sum(symmetric_controls),
             "learned_promoted":promoted,
             "structural_early_pareto_over_r2":bool(no_wrong and sb["qualified"]>=rb["qualified"]and sb["attempts"]<rb["attempts"]and sb["calls"]<rb["calls"]),
             "universal_superiority_established":False}
    r2.write(out,"development-receipt.json",dr);r2.write(out,"holdout-receipt.json",hr);r2.write(out,"study.json",receipt)
    return receipt

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo-root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    res=run_study({**{k:str(a.repo_root/k)for k in r2.PINS},"study_output":str(a.out)})
    print(json.dumps({k:v for k,v in res.items()if k not in ("sources","selected_model")},indent=2))
    if not res["passed"]:raise SystemExit(1)
