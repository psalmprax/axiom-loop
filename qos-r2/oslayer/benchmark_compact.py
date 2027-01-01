"""Actual 10M fresh native receipt, proof-reuse, and analytical timing."""
import argparse,json,statistics,tempfile,time
from pathlib import Path
from qos100k.stream10m.service import Service,VERSION
from qos100k.stream10m.verify import dense
try:
    from .compact_transfer import analytic_means,_block_matrix
    from .compact_cache import CompactProofCache
except ImportError:
    from compact_transfer import analytic_means,_block_matrix
    from compact_cache import CompactProofCache
def study(out):
    out.mkdir(parents=True,exist_ok=True)
    req={"version":VERSION,"qubits":10000000,"cubic_tiles":50000}
    dense_checks=0
    for n in (4,7,10,13,16):
        for k in range(1,(n-1)//3+1):
            z=analytic_means({"version":VERSION,"qubits":n,"cubic_tiles":k})
            assert [(r["numerator"],r["denominator_exponent"])for r in z["observables"]]==dense(n,k)
            dense_checks+=9
    times=[]
    for _ in range(20):
        _block_matrix.cache_clear()
        t=time.perf_counter_ns();a=analytic_means(req);times.append(time.perf_counter_ns()-t)
    with tempfile.TemporaryDirectory(prefix="qos-r2-compact-")as tmp:
        service=Service(Path(tmp)/"jobs.sqlite",Path(tmp)/"build");cache=CompactProofCache(service)
        t=time.perf_counter_ns();fresh=cache.fresh("sam",req);fresh_ns=time.perf_counter_ns()-t
        native=fresh["native_receipt"]["result"]["native"]
        assert fresh["analytical_verification"]==a
        j=fresh["native_receipt"]["job_id"];anchor=fresh["native_receipt"]["result_sha256"]
        rows=[];receipts=[]
        for _ in range(5):
            _block_matrix.cache_clear();t=time.perf_counter_ns();r=cache.reuse("sam",req,j,anchor);rows.append(time.perf_counter_ns()-t)
            assert r["prior_native_result"]==fresh["native_receipt"]["result"] and r["analytical_verification"]==a and r["new_native_basis_lanes"]==0
            receipts.append(r)
        audits=[cache.audit_reuse("sam",r["event"]["id"],req,r["event_sha256"])for r in receipts]
        result={"passed":True,"scope":"Actual 10M compact native gate/dirty-lane evidence acquired once; proof-bound lookup reuses anchored historical receipt, independently recomputes 9 exact dyadic means. No new native lanes on cache hit; analytical-only route does not establish literal gate hashes/dirty replay.",
                "request":req,"request_bytes":len(__import__('json').dumps(req,sort_keys=True,separators=(",",":"))),"dense_exact_observable_checks":dense_checks,
                "analytic":a,"analytic_cold_matrix_timings_ns":times,"analytic_median_ns":int(statistics.median(times)),
                "native_fresh_full_service_ns":fresh_ns,"native_literal_observable_seconds":str(native["full_observable_seconds"]),
                "native_fresh":fresh,"proof_reuse_timings_ns":rows,"proof_reuse_median_ns":int(statistics.median(rows)),
                "proof_reuses":receipts,"proof_reuse_audits":audits}
        (out/"compact-r2-study.json").write_text(json.dumps(result,sort_keys=True,indent=2));return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=study(a.out);print({k:r[k]for k in ("analytic_median_ns","native_fresh_full_service_ns","native_literal_observable_seconds","proof_reuse_median_ns")})
