"""Resumable, exact-replay scientific portfolio over the fixed NEXUS host router.

No self-modification, automatic hardware execution, or global performance claim.
Deterministic per-operation evidence only; never compare unlike resource units.
"""
from __future__ import annotations
from pathlib import Path
from contextlib import contextmanager
import argparse, hashlib, json, os, re, math, tempfile
from axiom_loop.nexusq import scientific_dispatch as router

REQUEST="nexus.scientific.portfolio.v1"
STATE="nexus.scientific.portfolio-checkpoint.v1"
RESULT="nexus.scientific.portfolio-result.v1"
CHECKPOINTED={"discovery.implicit_polynomial","quantum.compiler.optimize"}
MAX_OPS=8
MAX_ROUNDS=4
MAX_BYTES=24_000_000

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value):return router.digest(value)
def source_identity():
    return {"portfolio":sha(__file__),"router":sha(router.__file__),"adapter_pins":json.loads(router.canonical(router.ADAPTERS))}
def strictly_int(v,lo,hi):return type(v) is int and lo<=v<=hi
def validate(request):
    if type(request) is not dict or set(request)!={"schema","operations"} or request["schema"]!=REQUEST or type(request["operations"]) is not list or not 1<=len(request["operations"])<=MAX_OPS:raise ValueError("portfolio schema/bounds")
    ids=set()
    for item in request["operations"]:
        if type(item) is not dict or set(item)!={"id","request"} or type(item["id"]) is not str or re.fullmatch(r"[a-z][a-z0-9_-]{0,31}",item["id"]) is None or item["id"] in ids:raise ValueError("portfolio operation ID")
        ids.add(item["id"]);op,_=router.validate(item["request"])
        if op==router.RECURSIVE:raise ValueError("nested recursive fleet not supported")
    if len(router.canonical(request))>router.MAX_JSON:raise ValueError("portfolio byte budget")
    return request

def receipt_valid(r,req):
    if type(r) is not dict or r.get("schema")!=router.RESULT or r.get("operation")!=req["operation"] or r.get("input_sha256")!=req["input_sha256"] or r.get("verified") is not True or type(r.get("proof")) is not dict or type(r.get("metrics")) is not dict or type(r.get("source_sha256")) is not str or re.fullmatch(r"[0-9a-f]{64}",r["source_sha256"]) is None:return False
    if r.get("result_sha256")!=digest({k:v for k,v in r.items() if k!="result_sha256"}):return False
    return r["proof"].get("exact_result_sha256")==digest(r.get("exact_result"))

def metric_vector(r):
    """Only deterministic, bounded comparison dimensions; no timing rank."""
    op=r["operation"];m=r["metrics"]
    if op=="discovery.implicit_polynomial":
        if type(m.get("checkpoint_reused")) is not bool:raise ValueError("discovery replay counter")
        return {"proposal_runs":int(not m["checkpoint_reused"])}
    if op=="quantum.compiler.optimize":
        values=m.get("selected")
        if type(values) is not dict or not values or any(type(v) is not int or v<0 for v in values.values()):raise ValueError("compiler resource vector")
        return dict(values)
    if op=="simulation.structured_terminal":
        v=m.get("distinct_component_evaluations")
        if not strictly_int(v,1,64):raise ValueError("structured component work")
        return {"distinct_component_evaluations":v}
    if op=="optimization.shortest_paths":
        v=m.get("baseline_total_work")
        if type(v) is not int or not 0<=v<=10_000_000:raise ValueError("shortest path work")
        return {"retained_solver_total_work":v}
    # Other routes expose matched runtime/noise/shape metrics, not directly
    # comparable across separate executions. Replay verifies the result but
    # deliberately never promotes from noisy timings.
    return {}

def dominates(new,old):
    return bool(new) and new.keys()==old.keys() and all(new[k]<=old[k] for k in old) and any(new[k]<old[k] for k in old)

@contextmanager
def lockdir(root):
    import fcntl
    if root.is_symlink():raise ValueError("symlink work directory")
    root.mkdir(parents=True,exist_ok=True)
    fd=os.open(root/"portfolio.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);yield
    finally:os.close(fd)

def save_state(path,state):
    payload={**state,"seal":digest(state)}
    if len(router.canonical(payload))>MAX_BYTES:raise ValueError("portfolio checkpoint byte cap")
    router.atomic_json(path,payload)

def read_state(path):
    # Router requests deliberately refuse floats. Receipts contain measured
    # timing diagnostics; allow finite floats here only, never as costs.
    path=Path(path)
    if path.is_symlink():raise ValueError("symlink portfolio checkpoint")
    with path.open("rb") as f:data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError("portfolio checkpoint byte cap")
    def pairs(xs):
        a={}
        for k,v in xs:
            if k in a:raise ValueError("duplicate key")
            a[k]=v
        return a
    def number(x):
        f=float(x)
        if not math.isfinite(f):raise ValueError("nonfinite receipt timing")
        return f
    return json.loads(data,object_pairs_hook=pairs,parse_float=number,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite JSON")))

def hash_string(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}",value) is not None

def child_snapshot(path):
    if path.is_symlink() or not path.is_file():raise ValueError("child checkpoint must be regular file")
    with path.open("rb") as f:data=f.read(router.MAX_JSON+1)
    if len(data)>router.MAX_JSON:raise ValueError("child checkpoint byte bound")
    return data

def bytes_sha(data):return hashlib.sha256(data).hexdigest()

def restore_child(path,prior):
    """Only call after a trusted prior snapshot and attempted dispatch.
    A post-dispatch symlink is replaced as a directory entry, never followed.
    Returns whether bytes had to be restored.
    """
    try:
        if child_snapshot(path)==prior:return False
    except (ValueError,OSError):pass
    fd,tmp=tempfile.mkstemp(prefix=".portfolio-rollback-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(prior);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        dfd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
        if child_snapshot(path)!=prior:raise OSError("child rollback readback mismatch")
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return True

def load_state(path,request):
    base={"schema":STATE,"binding":digest(request),"source_identity":source_identity(),"entries":{}}
    if path.is_symlink():raise ValueError("symlink portfolio checkpoint")
    if not path.exists():return base
    old=read_state(path)
    if type(old) is not dict or set(old)!={*base,"seal"} or old["seal"]!=digest({k:v for k,v in old.items() if k!="seal"}) or any(old[k]!=base[k] for k in ("schema","binding","source_identity")) or type(old["entries"]) is not dict:raise ValueError("portfolio stale/corrupt checkpoint")
    ops={i["id"]:i["request"] for i in request["operations"]}
    for key,e in old["entries"].items():
        if key not in ops or type(e) is not dict or set(e)!={"attempts","incumbent","cost","child_sha256","history"} or not strictly_int(e["attempts"],1,MAX_ROUNDS) or type(e["history"]) is not list or len(e["history"])!=e["attempts"]:raise ValueError("checkpoint entry")
        r=e["incumbent"]
        if r is not None and (not receipt_valid(r,ops[key]) or metric_vector(r)!=e["cost"]):raise ValueError("checkpoint incumbent identity")
        if r is None and (e["cost"] is not None or e["child_sha256"] is not None):raise ValueError("checkpoint missing incumbent")
        if r is not None:
            if ops[key]["operation"] in CHECKPOINTED:
                if not hash_string(e["child_sha256"]):raise ValueError("checkpoint child identity")
            elif e["child_sha256"] is not None:raise ValueError("unexpected child identity")
        for idx,h in enumerate(e["history"],1):
            if type(h) is not dict or h.get("id")!=key or type(h.get("round")) is not int or h["round"]!=idx or type(h.get("verified_this_attempt")) is not bool or type(h.get("child_rollback")) is not bool:raise ValueError("checkpoint history")
            if h["verified_this_attempt"]:
                if h.get("decision") not in ("admitted_baseline","promoted_verified_reuse","retained_verified_incumbent") or type(h.get("observed_cost")) is not dict or any(type(v) is not int or v<0 for v in h["observed_cost"].values()) or not hash_string(h.get("receipt_sha256")) or not hash_string(h.get("exact_result_sha256")):raise ValueError("checkpoint verified history")
            elif h.get("decision") not in ("refused_retained_incumbent","refused_no_incumbent") or type(h.get("reason")) is not str:raise ValueError("checkpoint refused history")
    return {k:old[k] for k in base}

def run(request,workdir,*,max_jobs=MAX_OPS,rounds=2,native_dir=None,gtc_root=None,rustc=None):
    """One bounded campaign. Reopen exact plan to resume incomplete rounds."""
    validate(request)
    if not strictly_int(max_jobs,1,MAX_OPS*MAX_ROUNDS) or not strictly_int(rounds,1,MAX_ROUNDS):raise ValueError("portfolio work bounds")
    root=Path(workdir)
    # Caller-controlled path, not given by a scientific request.
    with lockdir(root):
        path=root/"portfolio.json";state=load_state(path,request)
        entries=state["entries"];scheduled=[];fresh=0;replays=0;promoted=0;refused=0
        for _ in range(max_jobs):
            todo=[i for i in request["operations"] if entries.get(i["id"],{}).get("attempts",0)<rounds]
            if not todo:break
            item=min(todo,key=lambda i:(entries.get(i["id"],{}).get("attempts",0),request["operations"].index(i)))
            key,req=item["id"],item["request"];op=req["operation"]
            e=entries.get(key,{"attempts":0,"incumbent":None,"cost":None,"child_sha256":None,"history":[]})
            old=e["incumbent"];e["attempts"]+=1
            child=root/(key+".child.json") if op in CHECKPOINTED else None
            expected=e["child_sha256"]
            prior=None;dispatched=False;rolled_back=False
            try:
                # The child may be a proof-bearing file, never arbitrary code.
                # Preserve exact bytes only after checking against incumbent
                # hash. Preflight tampering must never trigger restoration.
                if child is not None:
                    if child.is_symlink():raise ValueError("child checkpoint symlink refused")
                    if expected is not None:
                        snap=child_snapshot(child)
                        if bytes_sha(snap)!=expected:raise ValueError("child checkpoint changed; incumbent retained, no fresh verification")
                        prior=snap
                    elif child.exists():raise ValueError("unadmitted child checkpoint exists")
                dispatched=True
                if old is None:fresh+=1
                else:replays+=1
                r=router.dispatch(req,native_dir=native_dir,checkpoint=child,gtc_root=gtc_root,rustc=rustc)
                if not receipt_valid(r,req):raise ValueError("route refused or receipt contract mismatch")
                cost=metric_vector(r)
                if old is not None and (r["source_sha256"]!=old["source_sha256"] or digest(r["exact_result"])!=digest(old["exact_result"])):
                    raise ValueError("exact result/source changed; incumbent retained")
                current=bytes_sha(child_snapshot(child)) if child is not None else None
                # First admission is not a new portfolio superiority claim.
                if old is None:decision="admitted_baseline"
                elif dominates(cost,e["cost"]):decision="promoted_verified_reuse"
                else:
                    # A tied/losing execution cannot change the prior child.
                    if prior is not None and current!=expected:rolled_back=restore_child(child,prior)
                    decision="retained_verified_incumbent"
                receipt={"id":key,"round":e["attempts"],"decision":decision,"verified_this_attempt":True,"observed_cost":cost,"receipt_sha256":r["result_sha256"],"exact_result_sha256":digest(r["exact_result"]),"child_rollback":rolled_back}
                if decision in ("admitted_baseline","promoted_verified_reuse"):
                    e.update(incumbent=r,cost=cost,child_sha256=current)
                    if decision=="promoted_verified_reuse":promoted+=1
            except (ValueError,TypeError,ArithmeticError,OSError,RuntimeError,KeyError) as exc:
                reason=str(exc)
                if dispatched and prior is not None:
                    try:rolled_back=restore_child(child,prior) or rolled_back
                    except (ValueError,OSError) as rollback_exc:reason+="; child rollback failed: "+str(rollback_exc)
                refused+=1;receipt={"id":key,"round":e["attempts"],"decision":"refused_retained_incumbent" if old else "refused_no_incumbent","verified_this_attempt":False,"reason":reason[:500],"child_rollback":rolled_back}
            e["history"].append(receipt);entries[key]=e;scheduled.append(receipt)
            save_state(path,state)
        return {"schema":RESULT,"source_sha256":source_identity()["portfolio"],"input_sha256":digest(request),
                "scope":"bounded fixed-operation independent replays; deterministic per-route work only, no runtime or cross-domain superiority; no code modification",
                "verified":bool(scheduled) and refused==0,"status":"partial_or_refused" if refused else ("replayed" if scheduled else "no_new_work"),
                "metrics":{"fresh_router_calls":fresh,"replay_router_calls":replays,"promoted_reuse":promoted,"refused":refused,"attempted":len(scheduled),"completed_operations":sum(e["attempts"]>=rounds for e in entries.values())},
                "attempts":scheduled,"checkpoint_sha256":sha(path) if path.exists() else None,
                "incumbent_summaries":{k:{"cost":e["cost"],"attempts":e["attempts"],"historical_verified_receipt_sha256":e["incumbent"]["result_sha256"] if e["incumbent"] else None} for k,e in entries.items()}}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--input",type=Path,required=True);p.add_argument("--workdir",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--max-jobs",type=int,default=MAX_OPS);p.add_argument("--rounds",type=int,default=2);p.add_argument("--native-dir",type=Path);p.add_argument("--gtc-root",type=Path);p.add_argument("--rustc",type=Path)
    a=p.parse_args()
    if a.input.resolve()==a.output.resolve() or (a.input.exists() and a.output.exists() and os.path.samefile(a.input,a.output)) or a.output.resolve().is_relative_to(a.workdir.resolve()) or a.input.resolve().is_relative_to(a.workdir.resolve()) or (a.native_dir and a.output.resolve().is_relative_to(a.native_dir.resolve())):raise ValueError("protected path alias")
    out=run(router.read_json(a.input),a.workdir,max_jobs=a.max_jobs,rounds=a.rounds,native_dir=a.native_dir,gtc_root=a.gtc_root,rustc=a.rustc);router.atomic_json(a.output,out)
    return 0 if out["verified"] or out["status"]=="no_new_work" else 2
if __name__=="__main__":raise SystemExit(main())
