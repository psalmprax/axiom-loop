"""Portable R2 measurement job and compact-observable entrypoint."""
from pathlib import Path
import argparse,json,sys
from qos100k.oslayer.ir import MAX_CIRCUIT_BYTES
from qos100k.stream10m.service import Service,VERSION,Refused
try:
    from .runtime_r2 import RuntimeR2
    from .compact_transfer import analytic_means
    from .compact_cache import CompactProofCache
except ImportError:
    from runtime_r2 import RuntimeR2
    from compact_transfer import analytic_means
    from compact_cache import CompactProofCache

def emit(x):print(json.dumps(x,indent=2,sort_keys=True,allow_nan=False))

def main(argv=None):
    p=argparse.ArgumentParser(description="AXIOM-QOS R2 content-addressed runtime")
    p.add_argument("--db",default="qos-r2-jobs.sqlite3");p.add_argument("--namespace",default="local");p.add_argument("--build-dir",default="qos-r2-native-build")
    c=p.add_subparsers(dest="cmd",required=True)
    for n in ("backends","storage"):c.add_parser(n)
    s=c.add_parser("submit");s.add_argument("circuit",type=Path);s.add_argument("--backend",required=True);s.add_argument("--shots",type=int,required=True)
    s.add_argument("--seed",type=int,default=0);s.add_argument("--batch-size",type=int,default=256);s.add_argument("--allow-unverified",action="store_true")
    for n in ("run","status","cancel","receipt","audit","recover-stale"):
        q=c.add_parser(n);q.add_argument("job_id")
        if n=="run":q.add_argument("--max-batches",type=int)
        if n=="receipt":q.add_argument("--full",action="store_true")
        if n=="audit":q.add_argument("--replay",action="store_true");q.add_argument("--expected-event-head")
    for n in ("compact-mean","compact-native","compact-reuse","compact-audit"):
        q=c.add_parser(n);q.add_argument("--qubits",type=int,required=True);q.add_argument("--cubic-tiles",type=int,required=True)
        if n=="compact-reuse":q.add_argument("--origin",required=True);q.add_argument("--expected-result-sha",required=True)
        if n=="compact-audit":q.add_argument("--event-id",required=True);q.add_argument("--expected-event-sha",required=True)
    a=p.parse_args(argv);ns=a.namespace
    if a.cmd.startswith("compact-"):
        req={"version":VERSION,"qubits":a.qubits,"cubic_tiles":a.cubic_tiles}
        if a.cmd=="compact-mean":emit(analytic_means(req));return 0
        cache=CompactProofCache(Service(a.db,a.build_dir))
        if a.cmd=="compact-native":emit(cache.fresh(ns,req))
        elif a.cmd=="compact-reuse":emit(cache.reuse(ns,req,a.origin,a.expected_result_sha))
        else:emit(cache.audit_reuse(ns,a.event_id,req,a.expected_event_sha))
        return 0
    rt=RuntimeR2(a.db)
    if a.cmd=="backends":emit(rt.registry.list())
    elif a.cmd=="storage":emit(rt.storage_metrics(ns))
    elif a.cmd=="submit":
        if a.circuit.stat().st_size>MAX_CIRCUIT_BYTES:raise ValueError("IR file size quota")
        data=json.loads(a.circuit.read_text(encoding="utf-8"))
        j=rt.submit(ns,data,backend=a.backend,shots=a.shots,seed=a.seed,batch_size=a.batch_size,require_verified=not a.allow_unverified);emit(rt.status(ns,j))
    elif a.cmd=="run":
        r=rt.run(ns,a.job_id,max_batches=a.max_batches);emit(r)
        if r["state"]=="FAILED":return 1
    elif a.cmd=="status":emit(rt.status(ns,a.job_id))
    elif a.cmd=="cancel":emit({"state":rt.cancel(ns,a.job_id)})
    elif a.cmd=="receipt":emit(rt.receipt(ns,a.job_id,compact=not a.full))
    elif a.cmd=="audit":emit(rt.audit(ns,a.job_id,replay=a.replay,expected_event_head=a.expected_event_head))
    elif a.cmd=="recover-stale":emit({"state":rt.recover_stale(ns,a.job_id)})
    return 0
if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,KeyError,OverflowError,RuntimeError,OSError)as exc:
        print(type(exc).__name__+": "+str(exc),file=sys.stderr);raise SystemExit(2)
