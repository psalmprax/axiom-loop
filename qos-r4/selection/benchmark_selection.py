"""Frozen history + development prior; matched actual R4 controller holdout."""
from pathlib import Path
import argparse,hashlib,json,random,sqlite3,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[2]
for p in (ROOT/"qos-r3/optimizer",ROOT/"qos-r3/structured",ROOT/"qos-r4/engine",ROOT/"qos-r4/selection"):
    sys.path.insert(0,str(p))
from selector import Selector,features,train,digest,canonical
import controller as controller
from cli_r4 import registry
import checkpoint_optimizer as r3
DEV_SEED=202612311601
HOLDOUT_SEED=202612311799

def seed_identity(c):return c
def make_case(family,seed,wide=False):
    rng=random.Random(seed);n=100000 if wide else (24+rng.randrange(12));g=[]
    # Fresh physical wire chart, indices disjoint within each block.
    wires=rng.sample(range(n),18);a,b,c,d,e,f,h,i,j,k,l,m,o,p,q,r,s,t=wires
    def inverse_block():
        return [["CCX",a,b,c],["X",d],["CX",e,f],["CCX",b,a,c],["CX",e,f],["X",d]]
    def dense_block(size):
        ins=[b,c,d,e][:size];outs=[f,h,i,j][:size];edges=[["CCX",a,x,y]for x in ins for y in outs];rng.shuffle(edges);return edges
    def commute_block():
        # Shared target or control, no disjoint cancellation:
        # toggles commute but exact disjoint feature cannot remove the pair.
        return [["CCX",a,b,c],["CX",d,c],["CX",a,e],["CCX",b,a,c],["CX",d,c]]
    if family=="inverse":
        g=inverse_block()+[["CX",k,l],["CZ",m,o]]+inverse_block()
    elif family=="rank":
        g=dense_block(3+rng.randrange(2))+[["X",k],["H",l]]+dense_block(3)
    elif family=="commuting":
        g=commute_block()+[["H",m]]+commute_block()
    elif family=="mixed":
        g=dense_block(4)+inverse_block()+commute_block()+[["CZ",m,o]]+dense_block(3)+inverse_block()
    elif family=="plateau":
        g=[["CCX",a,b,c],["CX",c,d],["X",e],["T",f],["CX",h,i],["CCZ",j,k,l],["H",m],["X",o]]
    elif family=="barrier":
        # Identical gates straddle opaque barriers; unsafe cancellation
        # must not be accepted. Rank local blocks alternate incompatible
        # controls/targets and may trade more CX for fewer CCX.
        g=[["CCX",a,b,c],["H",d],["CCX",b,a,c],["CX",c,d],["CCX",d,e,f],
           ["CCX",d,h,i],["CCX",a,j,k],["CX",k,a],["CCX",a,j,k],["T",l],["CX",m,o],["CX",m,o]]
    else:raise ValueError(family)
    # Add deterministic benign distinct wires/opaque phase to break duplicate signatures.
    if rng.randrange(2):g.insert(0,["X",p])
    g.append(["Z",q])
    if wide:
        # Width genuinely 100K; ~hundreds of active wires, not complete
        # 100K support. Actual historical full-width 100K artifacts handled separately.
        prefix=[]
        for _ in range(12):
            ws=rng.sample(range(n),8)
            prefix += [["CCX",ws[0],ws[1],ws[2]],["X",ws[3]],["CCX",ws[1],ws[0],ws[2]],["CX",ws[4],ws[5]]]
        g=prefix+g
    return {"version":"qos.circuit.v1","qubits":n,"gates":g,"measure":[a,c,d,q]}
def panels():
    families=("inverse","rank","commuting","mixed","plateau","barrier")
    dev=[];fresh=[]
    for i,f in enumerate(families):
        for j in range(2):
            c=make_case(f,DEV_SEED+i*100+j);dev.append({"name":f"dev-{f}-{j}","family":f,"circuit":c})
        for j in range(3):
            c=make_case(f,HOLDOUT_SEED+i*100+j);fresh.append({"name":f"fresh-{f}-{j}","family":f,"circuit":c})
    for i,f in enumerate(("inverse","mixed","commuting")):
        c=make_case(f,HOLDOUT_SEED+1000+i,True);fresh.append({"name":f"fresh-wide-{f}","family":f,"circuit":c})
    assert not {digest(r["circuit"])for r in dev}&{digest(r["circuit"])for r in fresh}
    assert len({digest(r["circuit"])for r in dev+fresh})==len(dev)+len(fresh)
    return dev,fresh
def _sha(path):
    with open(path,"rb")as f:return hashlib.file_digest(f,"sha256").hexdigest()
def history():
    obs=[];sources=[];summaries=[]
    for tag in ("primary","heldout"):
        base=ROOT/"qos-r3/optimizer/output";p=base/f"{tag}-checkpoint-result.json";dbp=base/f"{tag}-journal.sqlite"
        result=json.loads(p.read_bytes());r=result["receipt"]
        # Verify frozen record chain and actual immutable input artifact
        # digests; not a new complete ANF proof or rerun of R3 passes.
        with sqlite3.connect(dbp.resolve().as_uri()+"?mode=ro",uri=True)as db:
            src=r3._load(db,r["source_sha256"]);b=r3._load(db,r["best_sha256"])
            head,bh,m,na,seen=r3._chain(src,r["records"],r["lineage"])
            assert head==r["chain_head"]and bh==digest(b)==r["best_sha256"]and m==r["best_metric"]
            by={}
            for rec in r["records"]:
                if rec["pass"]["name"]=="adopt_verified_R2":continue
                h=rec["input_sha256"]
                if h not in by:
                    c=r3._load(db,h);assert digest(c)==h;by[h]=features(c)
                obs.append((by[h],rec))
        sources.append({"kind":"previous_frozen_100K_literal_history","tag":tag,"receipt_sha256":_sha(p),"journal_sha256":_sha(dbp),
                        "source_sha256":r["source_sha256"],"best_sha256":r["best_sha256"],"chain_head":r["chain_head"]})
        # At exact historical plateau only newly registered pass fingerprints
        # are eligible. No refeeding completed R3 methods.
        done={(x["input_sha256"],x["pass"]["fingerprint"])for x in r["records"]if x["reason"]in ("strict_pareto_exact","no_strict_pareto")}
        reg=registry();eligible=[(x,x.manifest())for x in reg if (r["best_sha256"],x.manifest()["fingerprint"])not in done]
        summaries.append({"tag":tag,"frozen_best_metric":r["best_metric"],"frozen_records":len(r["records"]),"historical_completed":len(done),
                          "eligible_new_passes":[x[1]["name"]for x in eligible],"no_historical_reruns":True,"sampled_features":features(b),
                          "scope":"frozen R3 chain/actual artifact digest checked; no new native shots or full proof rerun"})
    return obs,sources,summaries

class Timed:
    def __init__(self,model):self.selector=Selector(model);self.wall=0;self.cpu=0
    def __call__(self,*args):
        t=time.perf_counter_ns();cp=time.process_time_ns();r=self.selector(*args);self.wall+=time.perf_counter_ns()-t;self.cpu+=time.process_time_ns()-cp;return r

def make_seed(case,path):
    seed=[r3.Pass("selection_seed_identity","1",seed_identity)]
    src=case["circuit"];db=path/"r3.sqlite";r=r3.run(src,db,registry=seed)
    assert r["receipt"]["state"]=="converged"and r["circuit"]==src
    return db,r["receipt"],seed

def execute(case,root,reg,mode,model,*,training=False):
    root.mkdir(parents=True,exist_ok=True)
    db,prior,seed=make_seed(case,root)
    cp=root/"r4";a=controller.adopt_r3(cp,db,prior,prior_registry=seed)
    s=Timed(model)if mode=="adaptive"else None
    t=time.perf_counter_ns();cpu=time.process_time_ns();r=controller.run(cp,reg,selector=s,trusted_anchor=a["anchor"])
    wall=time.perf_counter_ns()-t;cpuns=time.process_time_ns()-cpu
    state=controller.read_json(cp/"state.json");best=controller.get_circuit(cp,state["best_sha256"])
    assert state["best_sha256"]==r["best_sha256"]
    # Independent final R3 semantic proof in addition to actual incremental controller proof.
    proof=r3.verify(case["circuit"],best);assert proof["passed"]
    assert r["state"]=="converged",(case["name"],mode,r)
    observations=[]
    if training:
        by={}
        for rec in state["events"]:
            h=rec["input"]
            if h not in by:by[h]=features(controller.get_circuit(cp,h))
            row={**rec,"pass":{"name":rec["pass"],"fingerprint":rec["fingerprint"]}}
            observations.append((by[h],row))
    row={"name":case["name"],"family":case["family"],"source_sha256":digest(case["circuit"]),"qubits":case["circuit"]["qubits"],"source_gates":len(case["circuit"]["gates"]),
         "mode":mode,"best_sha256":r["best_sha256"],"best_metric":r["best_metric"],"state":r["state"],"attempts":r["new_attempts"],"accepts":r["new_accepts"],
         "wall_ns":wall,"process_cpu_ns":cpuns,"validation_ns":r["validation_ns"],"pass_runs":r["pass_runs"],"proof_sha256":digest(proof),
         "selector_wall_ns":s.wall if s else 0,"selector_cpu_ns":s.cpu if s else 0,"selector_work":s.selector.work if s else None,
         "events":[{"pass":x["pass"],"fingerprint":x["fingerprint"],"input":x["input"],"output":x["output"],"decision":x["decision"],"reason":x["reason"]}for x in state["events"]]}
    return row,observations

def study(out):
    out.mkdir(parents=True,exist_ok=True)
    dev,fresh=panels();fresh_raw=canonical(fresh);dev_raw=canonical(dev)
    # Write both panels and commitments before collecting development outcomes.
    for name,raw in (("development",dev_raw),("fresh",fresh_raw)):
        p=out/f"{name}-panel.json"
        if p.exists():assert p.read_bytes()==raw
        else:p.write_bytes(raw)
        (out/f"{name}-panel.sha256").write_text(hashlib.sha256(raw).hexdigest()+"\n")
    fh=hashlib.sha256(fresh_raw).hexdigest();dh=hashlib.sha256(dev_raw).hexdigest()
    obs,sources,historic=history();reg=registry()
    with tempfile.TemporaryDirectory(prefix="qos-r4-selection-")as tmp:
        tmp=Path(tmp);development=[]
        for i,c in enumerate(dev):
            x,o=execute(c,tmp/f"dev-{i}",reg,"fixed",None,training=True);development.append(x);obs+=o
            print("dev",c["name"],x["attempts"],flush=True)
        sources.append({"kind":"fresh_disjoint_development_actual_R4_runs","fixture_sha256":dh,"cases":len(dev),"records_sha256":digest(development)})
        model=train(obs,sources=sources,fresh_fixture_sha256=fh)
        (out/"model.json").write_bytes(canonical(model))
        # Also model at documented root path for actual CLI integration.
        (Path(__file__).resolve().parent/"model.json").write_bytes(canonical(model))
        (out/"development-results.json").write_bytes(canonical(development))
        rows=[]
        for i,c in enumerate(fresh):
            values={}
            for mode in (("fixed","adaptive")if i%2==0 else("adaptive","fixed")):
                values[mode],_=execute(c,tmp/f"heldout-{i}-{mode}",reg,mode,model)
            a,b=values["fixed"],values["adaptive"]
            assert a["source_sha256"]==b["source_sha256"]
            rows.append(values)
            print("holdout",c["name"],a["attempts"],b["attempts"],a["best_metric"],b["best_metric"],flush=True)
    def sums(mode):
        return {k:sum(r[mode][k]for r in rows)for k in ("attempts","accepts","wall_ns","process_cpu_ns","validation_ns","selector_wall_ns","selector_cpu_ns")}
    def dominates(a,b):
        return a["gates"]<=b["gates"]and a["toffoli_like"]<=b["toffoli_like"]
    wins=sum(dominates(r["adaptive"]["best_metric"],r["fixed"]["best_metric"])and r["adaptive"]["best_metric"]!=r["fixed"]["best_metric"]for r in rows)
    losses=sum(not dominates(r["adaptive"]["best_metric"],r["fixed"]["best_metric"])for r in rows)
    equal=sum(r["adaptive"]["best_metric"]==r["fixed"]["best_metric"]for r in rows)
    a,b=sums("fixed"),sums("adaptive")
    result={"passed":True,"scope":"actual R4 controller frozen fresh literal panel, exact semantic proofs; order-only selector, no dropped eligible passes; timings local and paired counterbalanced",
            "model_sha256":digest(model),"fresh_fixture_sha256":fh,"development_fixture_sha256":dh,"development_cases":len(dev),"fresh_cases":len(fresh),
            "frozen_history":historic,"fixed":a,"adaptive":b,"final_equal":equal,"final_adaptive_strict_wins":wins,"final_adaptive_regressions_or_tradeoffs":losses,
            "eligible_for_work_count_candidate":losses==0 and b["attempts"]<a["attempts"],"automatic_promotion":False,"rows":rows}
    (out/"literal-selection-study.json").write_text(json.dumps(result,sort_keys=True,indent=2));return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=study(a.out.resolve());print(json.dumps({k:v for k,v in r.items()if k!="rows"},indent=2))
