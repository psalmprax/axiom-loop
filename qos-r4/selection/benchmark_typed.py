"""Actual R3 structured checkpoint history and order-only typed adapter study."""
from pathlib import Path
import tempfile,shutil,json,time,argparse,hashlib,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"qos-r3/structured"),str(ROOT/"qos-r4/selection")]
import structured as st
from typed_selector import train_typed,order_typed
from selector import digest,canonical

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def history(tmp):
    obs=[];sources=[]
    base=ROOT/"qos-r3/structured/demo-output"
    for p in sorted(base.glob("*.json")):
        if p.name=="receipt.json":continue
        d=json.loads(p.read_bytes());initial=d["base"]["initial"];policy=d["base"]["policy"]
        dest=tmp/p.name;shutil.copyfile(p,dest)
        q=st.Checkpoint(dest,initial,policy=policy);status=q.status()
        assert status["head"]==d["head"]
        obs.append((initial,d["events"],policy));sources.append({"file":p.name,"sha256":sha(p),"verified_checkpoint_head":status["head"],"events":status["events"],"scope":"pinned structured proof replay, no fresh native sampling"})
    return obs,sources

def execute(d,policy,p,model,adaptive):
    q=st.Checkpoint(p,d,policy=policy);seen=set();rows=[];selector_ns=0
    # Strong fixed baseline already uses relevant family registrations only.
    passes=[k for k,v in st.PASSES.items()if v[0]==d["family"]]
    t=time.perf_counter_ns()
    while True:
        now=q.status()["incumbent"];h=digest(now)
        eligible=[x for x in passes if (h,x)not in seen]
        if not eligible:break
        if adaptive:
            s=time.perf_counter_ns();ordered=order_typed(now,eligible,model,policy,st.PASSES);selector_ns+=time.perf_counter_ns()-s
            assert set(ordered)==set(eligible)and len(ordered)==len(eligible)
        else:ordered=eligible
        name=ordered[0];res=q.attempt(name);assert not res["skipped"];seen.add((h,name));rows.append({"pass":name,"input":h,"decision":res["result"]["decision"]})
    elapsed=time.perf_counter_ns()-t;final=q.status()
    # Actual restart: all passes completed on final incumbent, no new event.
    q=st.Checkpoint(p,d,policy=policy)
    for name in passes:assert q.attempt(name)["skipped"]
    return {"mode":"adaptive"if adaptive else"fixed","attempts":len(rows),"rows":rows,"final":final,"wall_ns":elapsed,"selector_ns":selector_ns}
def study(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qos-r4-typed-")as tmp:
        tmp=Path(tmp);obs,src=history(tmp);model=train_typed(obs)
        rows=[];cases=[]
        # Old frozen actual start templates (not fresh holdout).
        for n in (100000,10000000):
            for basis in("x","z"):cases.append(("historical-start",st.descriptor("ghz",n,"chain",basis),"pareto"))
            cases.append(("historical-start",st.descriptor("phase",n,"sandwich"),"pareto"))
        # New checkpoint starting-state jobs; known variants, not new physics.
        for n in (100000,10000000):
            for basis in("x","z"):cases.append(("new-checkpoint-known-variant",st.descriptor("ghz",n,"balanced",basis),"pareto"))
            cases.append(("new-checkpoint-known-variant",st.descriptor("phase",n,"chart"),"pareto"))
        cases.append(("explicit-weighted-known-variant",st.descriptor("phase",10000000,"chart"),"weighted-multiwire"))
        for i,(tag,d,p)in enumerate(cases):
            a=execute(d,p,tmp/f"new-{i}-f.json",model,False);b=execute(d,p,tmp/f"new-{i}-a.json",model,True)
            assert a["final"]["incumbent"]==b["final"]["incumbent"]and a["final"]["metrics"]==b["final"]["metrics"]
            rows.append({"tag":tag,"descriptor":d,"policy":p,"fixed":a,"adaptive":b})
        negatives=0
        for bad in ({**cases[0][1],"width":10000001},{**cases[0][1],"noise":"depolarizing"},{**cases[0][1],"readout":"forged"}):
            try:st.Checkpoint(tmp/"bad.json",bad);raise AssertionError("invalid accepted")
            except st.Refusal:negatives+=1
    # Separate default and explicit weighted tradeoff.
    sums={}
    for tag in ("historical-start","new-checkpoint-known-variant","explicit-weighted-known-variant"):
        p=[r for r in rows if r["tag"]==tag]
        sums[tag]={"cases":len(p),"fixed_attempts":sum(r["fixed"]["attempts"]for r in p),"adaptive_attempts":sum(r["adaptive"]["attempts"]for r in p),
                   "fixed_wall_ns":sum(r["fixed"]["wall_ns"]for r in p),"adaptive_wall_ns":sum(r["adaptive"]["wall_ns"]for r in p)}
    result={"passed":True,"scope":"actual pinned 100K/10M structured checkpoint proof replay and known typed variants only; no new native samples, no literal training leakage",
            "source_histories":src,"typed_model":model,"negative_descriptors_refused":negatives,
            "actual_fresh_native_shots":0,"expanded_gate_rows":0,"totals":sums,"rows":rows}
    (out/"typed-selection-study.json").write_text(json.dumps(result,sort_keys=True,indent=2));return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    print(json.dumps(study(a.out)["totals"],indent=2))
