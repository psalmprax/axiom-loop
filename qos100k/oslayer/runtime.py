"""Transactional, persistent local quantum workload service.

Not a physical OS/kernel or sandbox for adversarial local processes. The
database and trusted backend code must be protected by the host OS.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
from contextlib import contextmanager
import json,sqlite3,time,uuid
from pathlib import Path
from .ir import *
from .backends import Registry,default_registry

STATES={"QUEUED","RUNNING","SUCCEEDED","FAILED","CANCELLED"}
TERMINAL={"SUCCEEDED","FAILED","CANCELLED"}
SCHEMA=1

@dataclass(frozen=True)
class Quotas:
    max_jobs:int=128
    max_active_per_namespace:int=16
    max_running:int=2
    max_qubits_per_job:int=100_000
    max_total_qubits_running:int=200_000
    max_gates:int=2_000_000
    max_shots:int=100_000
    max_batch_shots:int=4096
    max_batch_result_bytes:int=8*1024*1024
    max_job_result_bytes:int=64*1024*1024
    max_total_payload_bytes:int=512*1024*1024
    max_backend_batch_memory:int=512*1024*1024
    max_total_backend_memory:int=1024*1024*1024
    max_backend_batch_work:int=10_000_000_000
    max_batches:int=4096
    lease_seconds:int=900
    def validate(self):
        for k,v in asdict(self).items():exact_integer(v,1,(1<<63)-1,k)
        if self.max_qubits_per_job>MAX_QUBITS or self.max_gates>MAX_GATES or self.max_shots>MAX_SHOTS or self.max_batch_shots>MAX_SHOTS:raise ValueError("quota exceeds ABI cap")

def _loads(b):return json.loads(b)
def _now():return time.time_ns()

class Runtime:
    def __init__(self,db,registry=None,quotas=Quotas()):
        quotas.validate()
        self.db=Path(db);self.db.parent.mkdir(parents=True,exist_ok=True)
        self.registry=registry if registry is not None else default_registry()
        self.quotas=quotas
        self._init()
    @contextmanager
    def connect(self,write=False,*,snapshot=True):
        db=sqlite3.connect(str(self.db),isolation_level=None,timeout=30)
        db.row_factory=sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=30000")
        try:
            if write:db.execute("BEGIN IMMEDIATE")
            elif snapshot:db.execute("BEGIN")
            yield db
            if write:db.commit()
        except BaseException:
            if write:db.rollback()
            raise
        finally:db.close()
    def _init(self):
        with self.connect(snapshot=False) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS metadata (k TEXT PRIMARY KEY,v TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs(
              id TEXT PRIMARY KEY, namespace TEXT NOT NULL, state TEXT NOT NULL,
              request BLOB NOT NULL, request_sha TEXT NOT NULL, circuit_sha TEXT NOT NULL,
              backend TEXT NOT NULL, backend_identity TEXT NOT NULL,
              qubits INTEGER NOT NULL, shots INTEGER NOT NULL, batch_size INTEGER NOT NULL,
              estimated_memory INTEGER NOT NULL, estimated_work INTEGER NOT NULL,
              next_shot INTEGER NOT NULL DEFAULT 0, batches INTEGER NOT NULL DEFAULT 0,
              result_bytes INTEGER NOT NULL DEFAULT 0, cancel_requested INTEGER NOT NULL DEFAULT 0,
              lease TEXT, expires_ns INTEGER, failure TEXT,
              created_ns INTEGER NOT NULL, updated_ns INTEGER NOT NULL,
              CHECK(state IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELLED'))
            );
            CREATE TABLE IF NOT EXISTS batches(
              job_id TEXT NOT NULL REFERENCES jobs(id), idx INTEGER NOT NULL, start INTEGER NOT NULL,
              shots INTEGER NOT NULL, seed INTEGER NOT NULL, result BLOB NOT NULL,
              result_sha TEXT NOT NULL, receipt BLOB NOT NULL,
              receipt_sha TEXT NOT NULL, PRIMARY KEY(job_id,idx)
            );
            CREATE TABLE IF NOT EXISTS events(
              job_id TEXT NOT NULL REFERENCES jobs(id), seq INTEGER NOT NULL,
              t_ns INTEGER NOT NULL, kind TEXT NOT NULL, payload BLOB NOT NULL,
              prev_sha TEXT NOT NULL,event_sha TEXT NOT NULL,PRIMARY KEY(job_id,seq)
            );
            CREATE INDEX IF NOT EXISTS jobs_namespace ON jobs(namespace,state);
            """)
        with self.connect(True) as db:
            row=db.execute("SELECT v FROM metadata WHERE k='schema'").fetchone()
            if row is None:
                db.execute("INSERT INTO metadata VALUES('schema',?)",(str(SCHEMA),))
                db.execute("INSERT INTO metadata VALUES('quota_policy',?)",(canonical(asdict(self.quotas)).decode(),))
            else:
                q=db.execute("SELECT v FROM metadata WHERE k='quota_policy'").fetchone()
                if row["v"]!=str(SCHEMA) or q is None or q["v"]!=canonical(asdict(self.quotas)).decode():
                    raise ValueError("database schema or quota policy mismatch")
    @staticmethod
    def _job(db,ns,job_id):
        valid_namespace(ns);valid_job_id(job_id)
        row=db.execute("SELECT * FROM jobs WHERE id=? AND namespace=?",(job_id,ns)).fetchone()
        if row is None:raise KeyError("job not found in namespace")
        return row
    @staticmethod
    def _event(db,job_id,kind,payload):
        latest=db.execute("SELECT seq,event_sha FROM events WHERE job_id=? ORDER BY seq DESC LIMIT 1",(job_id,)).fetchone()
        seq=0 if latest is None else latest["seq"]+1
        prev="0"*64 if latest is None else latest["event_sha"]
        ts=_now();d={"job_id":job_id,"seq":seq,"time_ns":ts,"kind":kind,"payload":payload,"prev_sha256":prev}
        h=digest(d)
        db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?)",(job_id,seq,ts,kind,canonical(payload),prev,h))
        return h
    @staticmethod
    def _request(row):
        raw=row["request"];r=_loads(raw)
        if sha_bytes(raw)!=row["request_sha"] or r["circuit_sha256"]!=row["circuit_sha"] or digest(r["circuit"])!=row["circuit_sha"]:
            raise ValueError("immutable request integrity mismatch")
        if (r["backend"],r["backend_identity"],r["shots"],r["batch_size"],r["namespace"],r["circuit"]["qubits"])!=(row["backend"],row["backend_identity"],row["shots"],row["batch_size"],row["namespace"],row["qubits"]):
            raise ValueError("mutable request metadata mismatch")
        if (r["estimated_resources"]["memory_bytes"],r["estimated_resources"]["work_units"])!=(row["estimated_memory"],row["estimated_work"]):raise ValueError("resource commitment mismatch")
        return r
    @staticmethod
    def _payload_usage(db):
        # Logical committed payload quota; SQLite file size/WAL are separate host resources.
        return db.execute("SELECT COALESCE(SUM(length(request)+result_bytes),0) AS n FROM jobs").fetchone()["n"]
    def _backend(self,row):
        r=self.registry.get(row["backend"])
        if r.identity!=row["backend_identity"]:raise ValueError("backend implementation identity changed; no silent resume")
        return r.backend
    @staticmethod
    def _estimate(backend,circuit,shots):
        obj=circuit.json();before=digest(obj);backend.validate(obj)
        if digest(obj)!=before:raise ValueError("backend validator changed input")
        src=circuit.json();e=backend.estimate(src,shots)
        if digest(src)!=before:raise ValueError("backend estimate changed input")
        if type(e)is not dict or set(e)!={"memory_bytes","work_units"}:raise ValueError("invalid backend resource estimate")
        for k,v in e.items():exact_integer(v,1,(1<<63)-1,k)
        return e
    def submit(self,namespace,circuit,*,backend,shots,seed=0,batch_size=256,require_verified=True):
        ns=valid_namespace(namespace);c=parse(circuit);q=self.quotas
        exact_integer(shots,1,q.max_shots,"shot quota")
        exact_integer(seed,0,(1<<63)-1,"seed")
        exact_integer(batch_size,1,q.max_batch_shots,"batch quota")
        if type(require_verified)is not bool:raise ValueError("verification policy type")
        if c.qubits>q.max_qubits_per_job or len(c.gates)>q.max_gates or (shots+batch_size-1)//batch_size>q.max_batches:raise ValueError("job capacity quota")
        reg=self.registry.get(backend);e=self._estimate(reg.backend,c,min(batch_size,shots))
        if e["memory_bytes"]>q.max_backend_batch_memory or e["memory_bytes"]>q.max_total_backend_memory or e["work_units"]>q.max_backend_batch_work:raise ValueError("backend admission budget")
        # No arbitrary code or filenames accepted in request fields.
        r={"version":"qos.job.v1","namespace":ns,"circuit":c.json(),"circuit_sha256":c.hash,"backend":backend,"backend_identity":reg.identity,
           "shots":shots,"seed":seed,"batch_size":batch_size,"require_verified":require_verified,"estimated_resources":e}
        raw=canonical(r);h=sha_bytes(raw);jid=uuid.uuid4().hex;ts=_now()
        with self.connect(True) as db:
            if db.execute("SELECT COUNT(*) AS n FROM jobs").fetchone()["n"]>=q.max_jobs:raise OverflowError("persistent job quota")
            if db.execute("SELECT COUNT(*) AS n FROM jobs WHERE namespace=? AND state IN ('QUEUED','RUNNING')",(ns,)).fetchone()["n"]>=q.max_active_per_namespace:raise OverflowError("namespace active job quota")
            if self._payload_usage(db)+len(raw)>q.max_total_payload_bytes:raise OverflowError("persistent payload quota")
            db.execute("""INSERT INTO jobs(id,namespace,state,request,request_sha,circuit_sha,backend,backend_identity,qubits,shots,batch_size,
                       estimated_memory,estimated_work,created_ns,updated_ns) VALUES(?,?,'QUEUED',?,?,?,?,?,?,?,?,?,?,?,?)""",
                       (jid,ns,raw,h,c.hash,backend,reg.identity,c.qubits,shots,batch_size,e["memory_bytes"],e["work_units"],ts,ts))
            self._event(db,jid,"SUBMITTED",{"request_sha256":h,"circuit_sha256":c.hash,"backend_identity":reg.identity,"resources":e})
        return jid
    def status(self,namespace,job_id):
        with self.connect() as db:
            j=self._job(db,namespace,job_id)
            r=self._request(j)
            return {"job_id":j["id"],"namespace":j["namespace"],"state":j["state"],"request_sha256":j["request_sha"],"circuit_sha256":j["circuit_sha"],
                    "backend":j["backend"],"qubits":j["qubits"],"shots":j["shots"],"completed_shots":j["next_shot"],"committed_batches":j["batches"],
                    "cancel_requested":bool(j["cancel_requested"]),"failure":j["failure"],"require_verified":r["require_verified"],"result_bytes":j["result_bytes"]}
    def cancel(self,namespace,job_id):
        with self.connect(True) as db:
            j=self._job(db,namespace,job_id)
            if j["state"] in TERMINAL:return j["state"]
            if not j["cancel_requested"]:
                state="CANCELLED" if j["state"]=="QUEUED" else "RUNNING"
                db.execute("UPDATE jobs SET cancel_requested=1,state=?,updated_ns=? WHERE id=?",(state,_now(),job_id))
                self._event(db,job_id,"CANCEL_REQUESTED",{"new_state":state,"completed_shots":j["next_shot"]})
                if state=="CANCELLED":self._event(db,job_id,"CANCELLED",{"completed_shots":j["next_shot"]})
            return "CANCELLED" if j["state"]=="QUEUED" else "RUNNING"
    def recover_stale(self,namespace,job_id):
        """Explicit takeover of expired deterministic backend lease.

        Old processes cannot commit after token revocation. They may still
        compute on host; the logical lease is not a host-process kill switch.
        """
        with self.connect(True) as db:
            j=self._job(db,namespace,job_id)
            if j["state"]!="RUNNING" or not j["expires_ns"] or j["expires_ns"]>_now():raise ValueError("lease is not stale")
            state="CANCELLED" if j["cancel_requested"] else "QUEUED"
            db.execute("UPDATE jobs SET state=?,lease=NULL,expires_ns=NULL,updated_ns=? WHERE id=?",(state,_now(),job_id))
            self._event(db,job_id,"STALE_LEASE_REVOKED",{"new_state":state,"completed_shots":j["next_shot"]})
            if state=="CANCELLED":self._event(db,job_id,"CANCELLED",{"completed_shots":j["next_shot"]})
            return state
    def _claim(self,ns,jid):
        q=self.quotas
        with self.connect(True) as db:
            j=self._job(db,ns,jid)
            if j["state"] in TERMINAL:return None
            if j["state"]!="QUEUED":raise RuntimeError("job is already running")
            self._request(j);self._backend(j)
            caps=db.execute("SELECT COUNT(*) AS n,COALESCE(SUM(qubits),0) AS q,COALESCE(SUM(estimated_memory),0) AS m FROM jobs WHERE state='RUNNING'").fetchone()
            if caps["n"]>=q.max_running or caps["q"]+j["qubits"]>q.max_total_qubits_running or caps["m"]+j["estimated_memory"]>q.max_total_backend_memory:
                raise OverflowError("running resource lease unavailable")
            token=uuid.uuid4().hex;ts=_now()
            db.execute("UPDATE jobs SET state='RUNNING',lease=?,expires_ns=?,updated_ns=? WHERE id=?",(token,ts+q.lease_seconds*10**9,ts,jid))
            self._event(db,jid,"CLAIMED",{"completed_shots":j["next_shot"],"resources":{"qubits":j["qubits"],"estimated_memory_bytes":j["estimated_memory"]}})
            return token
    @staticmethod
    def _check_lease(j,token):
        if j["state"]!="RUNNING" or j["lease"]!=token:raise RuntimeError("job worker lease revoked")
    def _cancel_if_requested(self,db,j):
        if not j["cancel_requested"]:return False
        db.execute("UPDATE jobs SET state='CANCELLED',lease=NULL,expires_ns=NULL,updated_ns=? WHERE id=?",(_now(),j["id"]))
        self._event(db,j["id"],"CANCELLED",{"completed_shots":j["next_shot"]})
        return True
    @staticmethod
    def _result_shape(result,c,shots):
        validate_json_result(result)
        if type(result)is not dict or type(result.get("shots"))is not int or result["shots"]!=shots or type(result.get("measurement_bits"))is not int or result["measurement_bits"]!=c.measurements or not is_sha(result.get("measurement_sha256")):
            raise ValueError("backend result metadata is invalid")
        if "counts" in result:
            counts=result["counts"]
            if type(counts)is not dict or any(type(k)is not str or len(k)!=c.measurements or set(k)-{"0","1"} or type(v)is not int or v<=0 for k,v in counts.items()) or sum(counts.values())!=shots:raise ValueError("backend counts are invalid")
        return canonical(result)
    @staticmethod
    def _verify_shape(receipt):
        validate_json_result(receipt)
        if type(receipt)is not dict or type(receipt.get("passed"))is not bool or type(receipt.get("independent"))is not bool or type(receipt.get("scope"))is not str or not receipt["scope"]:raise ValueError("invalid verification receipt")
        return canonical(receipt)
    def run(self,namespace,job_id,*,max_batches=None):
        """Execute all or a bounded number of batches; return durable status.

        max_batches allows cooperative yield/resume without changing batch seeds.
        """
        if max_batches is not None:exact_integer(max_batches,1,self.quotas.max_batches,"worker batch cap")
        token=self._claim(namespace,job_id)
        if token is None:return self.status(namespace,job_id)
        q=self.quotas;done=0
        try:
            while True:
                with self.connect(True) as db:
                    j=self._job(db,namespace,job_id);self._check_lease(j,token)
                    if self._cancel_if_requested(db,j):break
                    r=self._request(j);c=parse(r["circuit"]);backend=self._backend(j)
                    start=j["next_shot"];count=min(j["batch_size"],j["shots"]-start)
                    idx=j["batches"];seed=batch_seed(r["seed"],j["request_sha"],start,count)
                    if count<=0:raise ValueError("incoherent job progress")
                    db.execute("UPDATE jobs SET expires_ns=?,updated_ns=? WHERE id=?",(_now()+q.lease_seconds*10**9,_now(),job_id))
                # Execute outside SQLite write transactions. Each invocation has
                # a fresh immutable descriptor snapshot, never shared job data.
                obj=c.json();result=backend.execute(obj,count,seed)
                with self.connect(True) as db:
                    j=self._job(db,namespace,job_id);self._check_lease(j,token)
                    if self._cancel_if_requested(db,j):break
                if digest(obj)!=c.hash:raise ValueError("backend changed circuit descriptor")
                rb=self._result_shape(result,c,count)
                if len(rb)>q.max_batch_result_bytes:raise OverflowError("batch result quota")
                x=c.json();copy_result=_loads(rb);vr=backend.verify(x,count,seed,copy_result)
                if digest(x)!=c.hash or canonical(copy_result)!=rb:raise ValueError("verifier changed its inputs")
                vb=self._verify_shape(vr)
                if len(rb)+len(vb)>q.max_batch_result_bytes:raise OverflowError("batch payload quota")
                if r["require_verified"] and not vr["passed"]:raise ValueError("backend verification failed")
                with self.connect(True) as db:
                    j=self._job(db,namespace,job_id);self._check_lease(j,token)
                    if self._cancel_if_requested(db,j):break
                    if j["next_shot"]!=start or j["batches"]!=idx:raise RuntimeError("job progress changed")
                    size=len(rb)+len(vb)
                    if j["result_bytes"]+size>q.max_job_result_bytes or self._payload_usage(db)+size>q.max_total_payload_bytes:raise OverflowError("persistent result quota")
                    rh=sha_bytes(rb);vh=sha_bytes(vb)
                    db.execute("INSERT INTO batches VALUES(?,?,?,?,?,?,?,?,?)",(job_id,idx,start,count,seed,rb,rh,vb,vh))
                    nxt=start+count;done+=1
                    state="SUCCEEDED" if nxt==j["shots"] else "QUEUED" if max_batches is not None and done>=max_batches else "RUNNING"
                    nextlease=token if state=="RUNNING" else None
                    db.execute("""UPDATE jobs SET next_shot=?,batches=?,result_bytes=result_bytes+?,state=?,lease=?,expires_ns=?,updated_ns=? WHERE id=?""",
                               (nxt,idx+1,size,state,nextlease,_now()+q.lease_seconds*10**9 if nextlease else None,_now(),job_id))
                    self._event(db,job_id,"BATCH_COMMITTED",{"index":idx,"start":start,"shots":count,"seed":seed,"result_sha256":rh,"verification_sha256":vh,"verified":vr["passed"],"independent":vr["independent"]})
                    if state!="RUNNING":
                        self._event(db,job_id,state,{"completed_shots":nxt,"batches":idx+1})
                        break
        except Exception as e:
            # One failed batch cannot partially commit. Do not mark the job
            # failed if a different worker has revoked our token.
            with self.connect(True) as db:
                j=self._job(db,namespace,job_id)
                if j["state"]=="RUNNING" and j["lease"]==token:
                    if not self._cancel_if_requested(db,j):
                        failure=type(e).__name__+": "+str(e)[:512]
                        db.execute("UPDATE jobs SET state='FAILED',failure=?,lease=NULL,expires_ns=NULL,updated_ns=? WHERE id=?",(failure,_now(),job_id))
                        self._event(db,job_id,"FAILED",{"completed_shots":j["next_shot"],"failure":failure})
                else:raise
        return self.status(namespace,job_id)
    def receipt(self,namespace,job_id,*,compact=False):
        with self.connect() as db:
            j=self._job(db,namespace,job_id);r=self._request(j)
            batches=db.execute("SELECT * FROM batches WHERE job_id=? ORDER BY idx",(job_id,)).fetchall()
            events=db.execute("SELECT * FROM events WHERE job_id=? ORDER BY seq",(job_id,)).fetchall()
            rows=[{"index":b["idx"],"start":b["start"],"shots":b["shots"],"seed":b["seed"],"result_sha256":b["result_sha"],"receipt_sha256":b["receipt_sha"],
                   "result":_loads(b["result"]),"verification":_loads(b["receipt"])}for b in batches]
            return {"version":"qos.receipt.v1","job_id":job_id,"request":({k:v for k,v in r.items()if k!="circuit"} if compact else r),"request_sha256":j["request_sha"],"state":j["state"],"completed_shots":j["next_shot"],
                    "batches":rows,"all_backend_verified":bool(rows)and all(b["verification"]["passed"]for b in rows),
                    "all_independently_verified":bool(rows)and all(b["verification"]["passed"]and b["verification"]["independent"]for b in rows),
                    "complete_and_verified":j["state"]=="SUCCEEDED" and bool(rows)and all(b["verification"]["passed"]for b in rows),
                    "batch_digest_root":digest([[b["start"],b["shots"],b["seed"],b["result_sha256"],b["receipt_sha256"]]for b in rows]),
                    "event_head_sha256":events[-1]["event_sha"] if events else "0"*64}
    def audit(self,namespace,job_id,*,replay=False,expected_event_head=None):
        """Audit immutable request, event chain, committed batches, optionally backend replay.
        Event hash chain is tamper-evident relative to an external trusted head;
        a host database writer could recompute an unanchored chain.
        """
        with self.connect() as db:
            j=self._job(db,namespace,job_id);r=self._request(j);c=parse(r["circuit"])
            batches=db.execute("SELECT * FROM batches WHERE job_id=? ORDER BY idx",(job_id,)).fetchall()
            events=db.execute("SELECT * FROM events WHERE job_id=? ORDER BY seq",(job_id,)).fetchall()
        prev="0"*64;commits=[];submitted=None;last=None
        event_state=None;cancel_flag=False;progress=0
        for seq,e in enumerate(events):
            p=_loads(e["payload"])
            d={"job_id":job_id,"seq":seq,"time_ns":e["t_ns"],"kind":e["kind"],"payload":p,"prev_sha256":prev}
            if e["seq"]!=seq or e["prev_sha"]!=prev or digest(d)!=e["event_sha"]:raise ValueError("event chain mismatch")
            kind=e["kind"]
            if kind=="SUBMITTED":
                if seq!=0 or submitted is not None:raise ValueError("submission event mismatch")
                submitted=p;event_state="QUEUED"
            elif kind=="CLAIMED":
                if event_state!="QUEUED" or cancel_flag or p.get("completed_shots")!=progress:raise ValueError("invalid claimed transition")
                event_state="RUNNING"
            elif kind=="BATCH_COMMITTED":
                if event_state!="RUNNING" or cancel_flag or p.get("start")!=progress or p.get("index")!=len(commits):raise ValueError("invalid batch transition")
                exact_integer(p.get("shots"),1,j["batch_size"],"invalid event shot count");progress+=p["shots"];commits.append(p)
            elif kind=="CANCEL_REQUESTED":
                if event_state not in ("QUEUED","RUNNING") or cancel_flag or p.get("completed_shots")!=progress or p.get("new_state")!=("CANCELLED" if event_state=="QUEUED" else "RUNNING"):raise ValueError("invalid cancellation transition")
                cancel_flag=True
            elif kind=="STALE_LEASE_REVOKED":
                if event_state!="RUNNING" or p.get("completed_shots")!=progress or p.get("new_state")!=("CANCELLED" if cancel_flag else "QUEUED"):raise ValueError("invalid lease recovery transition")
                event_state=p["new_state"]
            elif kind in ("QUEUED","SUCCEEDED"):
                if event_state!="RUNNING" or cancel_flag or p.get("completed_shots")!=progress or p.get("batches")!=len(commits) or (kind=="SUCCEEDED")!=(progress==j["shots"]):raise ValueError("invalid completion/yield transition")
                event_state=kind
            elif kind=="CANCELLED":
                if not cancel_flag or event_state not in ("QUEUED","RUNNING","CANCELLED") or p.get("completed_shots")!=progress:raise ValueError("invalid cancelled transition")
                event_state="CANCELLED"
            elif kind=="FAILED":
                if event_state!="RUNNING" or cancel_flag or p.get("completed_shots")!=progress or p.get("failure")!=j["failure"]:raise ValueError("invalid failure transition")
                event_state="FAILED"
            else:raise ValueError("unknown event kind")
            prev=e["event_sha"];last=kind
        if event_state!=j["state"] or cancel_flag!=bool(j["cancel_requested"]) or progress!=j["next_shot"]:raise ValueError("durable state/event mismatch")
        if (j["state"]=="RUNNING")!=(j["lease"] is not None and j["expires_ns"] is not None):raise ValueError("durable lease/state mismatch")
        if not submitted or submitted["request_sha256"]!=j["request_sha"] or submitted["circuit_sha256"]!=j["circuit_sha"] or submitted["backend_identity"]!=j["backend_identity"]:raise ValueError("submission commitment mismatch")
        if expected_event_head is not None and prev!=expected_event_head:raise ValueError("externally anchored event head mismatch")
        if len(commits)!=len(batches) or len(batches)!=j["batches"]:raise ValueError("batch/event count mismatch")
        start=0;size=0;verified=0;independent=0
        backend=self._backend(j) if replay else None
        for i,b in enumerate(batches):
            result=_loads(b["result"]);vr=_loads(b["receipt"])
            rb=self._result_shape(result,c,b["shots"]);vb=self._verify_shape(vr)
            expected_count=min(j["batch_size"],j["shots"]-start)
            seed=batch_seed(r["seed"],j["request_sha"],start,expected_count)
            if b["idx"]!=i or b["start"]!=start or b["shots"]!=expected_count or b["seed"]!=seed or sha_bytes(rb)!=b["result_sha"] or sha_bytes(vb)!=b["receipt_sha"]:raise ValueError("batch integrity mismatch")
            event={"index":i,"start":start,"shots":expected_count,"seed":seed,"result_sha256":b["result_sha"],"verification_sha256":b["receipt_sha"],"verified":vr["passed"],"independent":vr["independent"]}
            if commits[i]!=event:raise ValueError("batch event mismatch")
            if r["require_verified"] and not vr["passed"]:raise ValueError("unverified committed batch")
            if replay:
                fresh=backend.verify(c.json(),expected_count,seed,result)
                self._verify_shape(fresh)
                if fresh!=vr or (r["require_verified"] and not fresh["passed"]):raise ValueError("backend receipt replay mismatch")
            start+=expected_count;size+=len(rb)+len(vb);verified+=int(vr["passed"]);independent+=int(vr["passed"]and vr["independent"])
        if start!=j["next_shot"] or size!=j["result_bytes"] or (j["state"]=="SUCCEEDED")!=(start==j["shots"]):raise ValueError("job progress integrity mismatch")
        if j["state"] in TERMINAL and last!=j["state"]:raise ValueError("terminal event mismatch")
        return {"passed":True,"job_id":job_id,"event_head_sha256":prev,"external_anchor_checked":expected_event_head is not None,
                "batches":len(batches),"shots":start,"backend_receipt_replayed":replay,"verified_batches":verified,"independently_verified_batches":independent,
                "scope":"durable integrity and optional backend verifier replay; not hardware or arbitrary quantum accuracy certification"}
