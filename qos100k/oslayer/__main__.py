"""Portable CLI: python -m qos100k.oslayer --db PATH <command> ..."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from .runtime import Runtime
from .ir import MAX_CIRCUIT_BYTES

def emit(x):print(json.dumps(x,indent=2,sort_keys=True,allow_nan=False))

def main(argv=None):
    p=argparse.ArgumentParser(description="AXIOM local quantum workload service")
    p.add_argument("--db",default="qos-jobs.sqlite3");p.add_argument("--namespace",default="local")
    c=p.add_subparsers(dest="cmd",required=True)
    c.add_parser("backends")
    s=c.add_parser("submit");s.add_argument("circuit",type=Path);s.add_argument("--backend",required=True);s.add_argument("--shots",type=int,required=True)
    s.add_argument("--seed",type=int,default=0);s.add_argument("--batch-size",type=int,default=256);s.add_argument("--allow-unverified",action="store_true")
    for name in ("run","status","cancel","receipt","audit","recover-stale"):
        q=c.add_parser(name);q.add_argument("job_id")
        if name=="run":q.add_argument("--max-batches",type=int)
        if name=="receipt":q.add_argument("--compact",action="store_true")
        if name=="audit":
            q.add_argument("--replay",action="store_true")
            q.add_argument("--expected-event-head")
    d=c.add_parser("demo");d.add_argument("--qubits",type=int,default=100000);d.add_argument("--shots",type=int,default=32)
    a=p.parse_args(argv);rt=Runtime(a.db);ns=a.namespace
    if a.cmd=="backends":emit(rt.registry.list())
    elif a.cmd=="submit":
        if a.circuit.stat().st_size>MAX_CIRCUIT_BYTES:raise ValueError("IR file size quota")
        data=json.loads(a.circuit.read_text(encoding="utf-8"))
        j=rt.submit(ns,data,backend=a.backend,shots=a.shots,seed=a.seed,batch_size=a.batch_size,require_verified=not a.allow_unverified);emit(rt.status(ns,j))
    elif a.cmd=="run":
        r=rt.run(ns,a.job_id,max_batches=a.max_batches);emit(r)
        if r["state"]=="FAILED":return 1
    elif a.cmd=="status":emit(rt.status(ns,a.job_id))
    elif a.cmd=="cancel":emit({"state":rt.cancel(ns,a.job_id)})
    elif a.cmd=="receipt":emit(rt.receipt(ns,a.job_id,compact=a.compact))
    elif a.cmd=="audit":emit(rt.audit(ns,a.job_id,replay=a.replay,expected_event_head=a.expected_event_head))
    elif a.cmd=="recover-stale":emit({"state":rt.recover_stale(ns,a.job_id)})
    elif a.cmd=="demo":
        if not 3<=a.qubits<=100000:raise ValueError("demo width")
        # Basis-only service smoke test, not a superposition benchmark.
        ir={"version":"qos.circuit.v1","qubits":a.qubits,"gates":[["X",0],["X",1],["CCX",0,1,a.qubits-1]],"measure":[0,1,a.qubits-1]}
        j=rt.submit(ns,ir,backend="basis-exact-v1",shots=a.shots,batch_size=min(16,a.shots),seed=793)
        status=rt.run(ns,j);rec=rt.receipt(ns,j)
        emit({"status":status,"receipt":rec,"audit":rt.audit(ns,j,replay=True,expected_event_head=rec["event_head_sha256"])})
        if status["state"]!="SUCCEEDED":return 1
    return 0
if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,KeyError,OverflowError,RuntimeError,OSError) as exc:
        print(type(exc).__name__+": "+str(exc),file=sys.stderr);raise SystemExit(2)
