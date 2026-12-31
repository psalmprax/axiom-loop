"""Proof-bound reuse for the compact 10M native service.

A cache hit is an anchored prior receipt plus a fresh independent exact
analytical check of all nine observables, NOT a new native execution.
"""
from pathlib import Path
import hashlib,json,sqlite3,time,uuid
from qos100k.oslayer.ir import canonical,digest,valid_namespace,valid_job_id,is_sha
from qos100k.stream10m.service import Service,validate,verify_metrics,sha,Refused
try:
    from .compact_transfer import analytic_means
except ImportError:
    from compact_transfer import analytic_means
MAX_REUSES=1024

def _check(req,result):
    native=result["native"];prior=verify_metrics(req,native)
    if prior!=result["independent"]:raise Refused("original analytical receipt changed")
    for k in ("width","connected_chain_edges","cubic_tiles","baseline_total_gates","optimized_total_gates","baseline_CCZ","optimized_CCZ","basis_lanes_tested","actual_wire_bit_checks","phase_discrepancies","local_dirty_controls"):
        if type(native.get(k))is not int:raise Refused("native exact counter type")
    if native.get("passed")is not True or not is_sha(native.get("literal_gate_stream_baseline_sha256"))or not is_sha(native.get("literal_gate_stream_optimized_sha256")):raise Refused("native result metadata")
    a=analytic_means(req)
    for x,y in zip(a["observables"],native["observables"]):
        if type(y.get("query"))is not int or type(y.get("numerator"))is not int or type(y.get("denominator_exponent"))is not int or y.get("matched_literal")is not True:
            raise Refused("invalid native observable type")
        if x!={k:y[k]for k in ("query","numerator","denominator_exponent")}:raise Refused("independent nine-observable replay mismatch")
    return a

class CompactProofCache:
    def __init__(self,service:Service):
        self.service=service
        with sqlite3.connect(service.db)as d:
            d.execute("""CREATE TABLE IF NOT EXISTS phasechain_reuses(
              id TEXT PRIMARY KEY, ns TEXT NOT NULL, origin_id TEXT NOT NULL,
              request_sha TEXT NOT NULL, result_sha TEXT NOT NULL, source_sha TEXT NOT NULL,
              binary_sha TEXT NOT NULL, proof_sha TEXT NOT NULL, created_ns INTEGER NOT NULL,
              event_sha TEXT NOT NULL)""")
    def fresh(self,ns,req):
        valid_namespace(ns);validate(req)
        j=self.service.submit(ns,req);self.service.run(ns,j);rec=self.service.receipt(ns,j)
        if rec["request_sha256"]!=digest(req):raise Refused("fresh request mismatch")
        if sha(self.service.binary)!=rec["result"]["binary_sha256"]:raise Refused("native binary integrity")
        a=_check(req,rec["result"])
        return {"route":"fresh-native","native_receipt":rec,"analytical_verification":a,
                "new_native_basis_lanes":rec["result"]["native"]["basis_lanes_tested"]}
    def _anchor_lookup(self,d,ns,req,origin,expected_result_sha256):
        valid_namespace(ns);valid_job_id(origin);raw=validate(req)
        if not is_sha(expected_result_sha256):raise Refused("external receipt anchor required")
        d.row_factory=sqlite3.Row
        r=d.execute("SELECT * FROM phasechain_jobs WHERE id=? AND ns=?",(origin,ns)).fetchone()
        if r is None:raise KeyError("native receipt not found in namespace")
        if r["state"]!="SUCCEEDED"or r["request"]!=raw or r["request_sha"]!=digest(req):raise Refused("cache request mismatch")
        if hashlib.sha256(r["result"]).hexdigest()!=r["result_sha"]or r["result_sha"]!=expected_result_sha256:raise Refused("native receipt anchor mismatch")
        source=sha(self.service.source);binary=sha(self.service.binary)
        if source!=r["source_sha"]or binary!=r["binary_sha"]:raise Refused("native implementation changed")
        result=json.loads(r["result"])
        if result["source_sha256"]!=source or result["binary_sha256"]!=binary:raise Refused("result implementation identity mismatch")
        a=_check(req,result)
        return r,result,a,source,binary
    def reuse(self,ns,req,origin,expected_result_sha256):
        # No automatic fallback, recompilation, or duplicate native execution.
        with sqlite3.connect(self.service.db,isolation_level=None)as d:
            d.execute("BEGIN IMMEDIATE")
            try:
                r,result,a,source,binary=self._anchor_lookup(d,ns,req,origin,expected_result_sha256)
                if d.execute("SELECT COUNT(*) FROM phasechain_reuses").fetchone()[0]>=MAX_REUSES:raise OverflowError("proof reuse event quota")
                eid=uuid.uuid4().hex;ts=time.time_ns();proof=digest(a)
                event={"id":eid,"namespace":ns,"origin_job_id":origin,"request_sha256":r["request_sha"],"result_sha256":r["result_sha"],
                       "source_sha256":source,"binary_sha256":binary,"analytical_proof_sha256":proof,"created_ns":ts}
                h=digest(event)
                d.execute("INSERT INTO phasechain_reuses VALUES(?,?,?,?,?,?,?,?,?,?)",(eid,ns,origin,r["request_sha"],r["result_sha"],source,binary,proof,ts,h))
                d.commit()
            except BaseException:d.rollback();raise
        return {"route":"proof-reuse","event":event,"event_sha256":h,"prior_native_result":result,"analytical_verification":a,
                "new_native_basis_lanes":0,"original_native_basis_lanes":result["native"]["basis_lanes_tested"],
                "scope":"anchored historical native evidence reused; fresh exact independent all-nine observable verification; zero new native samples"}
    def audit_reuse(self,ns,eid,req,expected_event_sha256):
        valid_namespace(ns);valid_job_id(eid)
        if not is_sha(expected_event_sha256):raise Refused("external reuse event anchor required")
        with sqlite3.connect(self.service.db)as d:
            d.row_factory=sqlite3.Row
            row=d.execute("SELECT * FROM phasechain_reuses WHERE id=? AND ns=?",(eid,ns)).fetchone()
            if row is None:raise KeyError("reuse event not found in namespace")
            event={"id":eid,"namespace":ns,"origin_job_id":row["origin_id"],"request_sha256":row["request_sha"],"result_sha256":row["result_sha"],
                   "source_sha256":row["source_sha"],"binary_sha256":row["binary_sha"],"analytical_proof_sha256":row["proof_sha"],"created_ns":row["created_ns"]}
            if digest(event)!=row["event_sha"]or row["event_sha"]!=expected_event_sha256:raise Refused("reuse event integrity")
            r,result,a,source,binary=self._anchor_lookup(d,ns,req,row["origin_id"],row["result_sha"])
            if (source,binary,digest(a),r["request_sha"])!=(row["source_sha"],row["binary_sha"],row["proof_sha"],row["request_sha"]):raise Refused("reuse replay mismatch")
        return {"passed":True,"event_sha256":expected_event_sha256,"scope":"externally anchored original native receipt and fresh independent all-nine observable replay; no new native run"}
