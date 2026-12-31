"""AXIOM-QOS R3 persistent optimizer and unchanged R2 measurement CLI."""
from pathlib import Path
import argparse,gzip,json,sys
# Standalone research-layout CLI: no user PYTHONPATH setup required.
if not __package__:
    root=Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root))
    r2=root/"qos-r2"/"oslayer"
    if r2.is_dir():sys.path.insert(0,str(r2))
from qos100k.oslayer.ir import MAX_CIRCUIT_BYTES
try:
    from .auto_runtime import AutoRuntime,R3MeasurementRuntime
except ImportError:
    from auto_runtime import AutoRuntime,R3MeasurementRuntime

def emit(x):print(json.dumps(x,indent=2,sort_keys=True,allow_nan=False))
def circuit(path):
    if path.suffix==".gz":
        with gzip.open(path,"rb")as f:raw=f.read(MAX_CIRCUIT_BYTES+1)
    else:
        if path.stat().st_size>MAX_CIRCUIT_BYTES:raise ValueError("IR file size quota")
        raw=path.read_bytes()
    if len(raw)>MAX_CIRCUIT_BYTES:raise ValueError("decompressed IR size quota")
    return json.loads(raw)
def submit_args(p):
    p.add_argument("circuit",type=Path);p.add_argument("--backend",required=True);p.add_argument("--shots",type=int,required=True)
    p.add_argument("--seed",type=int,default=0);p.add_argument("--batch-size",type=int,default=256)
def optimizer_limits(p,*,rounds=False):
    if rounds:p.add_argument("--max-rounds",type=int,default=4)
    p.add_argument("--max-new-passes",type=int,default=64);p.add_argument("--max-seconds",type=int,default=120)
def automatic_flags(p):
    p.add_argument("--allow-verified-best",action="store_true",help="explicit paused, unblocked, independently verified current best only; never budget/refusal")
    p.add_argument("--run-measurement",action="store_true",help="execute R2 job after verified optimizer dispatch")
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",default="qos-r3.sqlite3");p.add_argument("--checkpoint-dir",default="qos-r3-checkpoints");p.add_argument("--namespace",default="local")
    c=p.add_subparsers(dest="cmd",required=True)
    for n in ("backends","storage"):c.add_parser(n)
    # R2-compatible literal measurement operations; no optimizer import.
    s=c.add_parser("submit");submit_args(s);s.add_argument("--allow-unverified",action="store_true")
    for n in ("run","status","cancel","receipt","audit","recover-stale"):
        q=c.add_parser(n);q.add_argument("job_id")
        if n=="run":q.add_argument("--max-batches",type=int)
        if n=="receipt":q.add_argument("--full",action="store_true")
        if n=="audit":q.add_argument("--replay",action="store_true");q.add_argument("--expected-event-head")
    s=c.add_parser("auto-submit",help="submit optimization, execute passes, and dispatch verified converged candidate immediately")
    submit_args(s);optimizer_limits(s,rounds=True);automatic_flags(s)
    s=c.add_parser("optimizer-submit",help="persist source without executing optimizer")
    submit_args(s);s.add_argument("--max-rounds",type=int,default=4)
    for n in ("resume","optimizer-run","optimizer-status","optimizer-receipt","optimizer-audit","optimizer-cancel","optimizer-recover-stale","dispatch","adopt"):
        q=c.add_parser(n);q.add_argument("optimizer_job_id")
        if n in ("resume","optimizer-run"):optimizer_limits(q)
        if n in ("resume","dispatch"):automatic_flags(q)
        if n=="optimizer-audit":q.add_argument("--reverify",action="store_true");q.add_argument("--expected-event-head")
        if n=="adopt":q.add_argument("--max-rounds",type=int)
    a=p.parse_args(argv);ns=a.namespace;rt=R3MeasurementRuntime(a.db)
    literal={"backends","storage","submit","run","status","cancel","receipt","audit","recover-stale"}
    if a.cmd in literal:
        if a.cmd=="backends":emit(rt.registry.list())
        elif a.cmd=="storage":emit(rt.storage_metrics(ns))
        elif a.cmd=="submit":
            j=rt.submit(ns,circuit(a.circuit),backend=a.backend,shots=a.shots,seed=a.seed,batch_size=a.batch_size,require_verified=not a.allow_unverified);emit(rt.status(ns,j))
        elif a.cmd=="run":
            r=rt.run(ns,a.job_id,max_batches=a.max_batches);emit(r)
            if r["state"]=="FAILED":return 1
        elif a.cmd=="status":emit(rt.status(ns,a.job_id))
        elif a.cmd=="cancel":emit({"state":rt.cancel(ns,a.job_id)})
        elif a.cmd=="receipt":emit(rt.receipt(ns,a.job_id,compact=not a.full))
        elif a.cmd=="audit":emit(rt.audit(ns,a.job_id,replay=a.replay,expected_event_head=a.expected_event_head))
        else:emit({"state":rt.recover_stale(ns,a.job_id)})
        return 0
    auto=AutoRuntime(a.db,a.checkpoint_dir,runtime=rt)
    if a.cmd in ("auto-submit","optimizer-submit"):
        data=circuit(a.circuit);kw=dict(backend=a.backend,shots=a.shots,seed=a.seed,batch_size=a.batch_size,max_rounds=a.max_rounds)
        if a.cmd=="optimizer-submit":j=auto.submit(ns,data,**kw);emit(auto.status(ns,j));return 0
        z=auto.auto_submit(ns,data,**kw,max_new_passes=a.max_new_passes,max_seconds=a.max_seconds,allow_verified_best=a.allow_verified_best)
    elif a.cmd=="resume":
        st=auto.run(ns,a.optimizer_job_id,max_new_passes=a.max_new_passes,max_seconds=a.max_seconds)
        if st["state"]in ("VERIFIED","DISPATCHED")or (a.allow_verified_best and st["state"]=="PAUSED"and st["receipt_sha256"]):
            z=auto.dispatch(ns,a.optimizer_job_id,allow_verified_best=a.allow_verified_best)
        else:z={"optimizer":st,"measurement":None,"idempotent":False}
    elif a.cmd=="dispatch":z=auto.dispatch(ns,a.optimizer_job_id,allow_verified_best=a.allow_verified_best)
    elif a.cmd=="optimizer-run":
        z=auto.run(ns,a.optimizer_job_id,max_new_passes=a.max_new_passes,max_seconds=a.max_seconds);emit(z);return int(z["state"]=="FAILED")
    elif a.cmd=="optimizer-status":emit(auto.status(ns,a.optimizer_job_id));return 0
    elif a.cmd=="optimizer-receipt":emit(auto.receipt(ns,a.optimizer_job_id));return 0
    elif a.cmd=="optimizer-audit":emit(auto.audit(ns,a.optimizer_job_id,reverify=a.reverify,expected_event_head=a.expected_event_head));return 0
    elif a.cmd=="optimizer-cancel":emit({"state":auto.cancel(ns,a.optimizer_job_id)});return 0
    elif a.cmd=="optimizer-recover-stale":emit({"state":auto.recover_stale(ns,a.optimizer_job_id)});return 0
    elif a.cmd=="adopt":emit(auto.adopt(ns,a.optimizer_job_id,max_rounds=a.max_rounds));return 0
    else:raise ValueError("unknown command")
    if a.run_measurement and z.get("measurement")is not None:
        z["measurement"]=rt.run(ns,z["measurement"]["job_id"])
    emit(z)
    return int(z["optimizer"]["state"]=="FAILED"or(z.get("measurement")or {}).get("state")=="FAILED")

if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,KeyError,OverflowError,RuntimeError,OSError)as exc:
        print(type(exc).__name__+": "+str(exc),file=sys.stderr);raise SystemExit(2)
