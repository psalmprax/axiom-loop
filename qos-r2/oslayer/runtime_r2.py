"""R2 content-addressed QOS job storage; preserve the R1 logical ABI/seed.

Each namespace owns its own immutable canonical circuit bytes. Job metadata
is stored once per job, circuit content once per namespace. Every read
reconstructs the exact original R1 request SHA-256 from the stored bytes in
streaming order; no trusted digest cache substitutes for reading the blob.
One execution invocation reuses a typed immutable circuit only after each
batch's independent rehash. Backends and their verification remain unchanged.
"""
from __future__ import annotations
from dataclasses import asdict
import hashlib,json,sqlite3,uuid,time
from pathlib import Path
from qos100k.oslayer.runtime import Runtime,Quotas,_now,_loads,TERMINAL
from qos100k.oslayer.ir import *
SCHEMA=2
CHUNK=1024*1024

def manifest_bytes(m):
    if type(m)is not dict or set(m)!={"version","namespace","circuit_sha256","backend","backend_identity","shots","seed","batch_size","require_verified","estimated_resources"}:
        raise ValueError("malformed content-addressed manifest")
    return canonical(m)

def stream_hash(m,chunks,*,capture=False):
    """Hash exact R1 canonical JSON without constructing the large object."""
    manifest_bytes(m)
    h=hashlib.sha256();c=hashlib.sha256();saved=bytearray() if capture else None;n=0
    h.update(b"{")
    for idx,k in enumerate(sorted(set(m)|{"circuit"})):
        if idx:h.update(b",")
        h.update(canonical(k));h.update(b":")
        if k=="circuit":
            for b in chunks:
                h.update(b);c.update(b);n+=len(b)
                if n>MAX_CIRCUIT_BYTES:raise OverflowError("stored circuit byte cap")
                if saved is not None:saved.extend(b)
        else:h.update(canonical(m[k]))
    h.update(b"}")
    return h.hexdigest(),c.hexdigest(),n,saved

def same_descriptor(obj,c):
    """Exact shape/type/bit equality instead of reserializing an input copy."""
    if type(obj)is not dict or set(obj)!={"version","qubits","gates","measure"}:return False
    if type(obj["version"])is not str or obj["version"]!=VERSION or type(obj["qubits"])is not int or obj["qubits"]!=c.qubits:return False
    gs=obj["gates"];ms=obj["measure"]
    if type(gs)is not list or type(ms)is not list or len(gs)!=len(c.gates)or len(ms)!=len(c.measure):return False
    for g,t in zip(gs,c.gates):
        if type(g)is not list or len(g)!=len(t)or type(g[0])is not str or g[0]!=t[0]:return False
        for a,b in zip(g[1:],t[1:]):
            if type(a)is not int or a!=b:return False
    return all(type(a)is int and a==b for a,b in zip(ms,c.measure))

class RuntimeR2(Runtime):
    def __init__(self,db,registry=None,quotas=Quotas()):
        self.work={"circuit_blob_verifications":0,"circuit_blob_bytes_hashed":0,"execution_circuit_parses":0,"execution_circuit_reuses":0,
                   "descriptor_structural_checks":0,"unique_objects_inserted":0,"dedup_insert_hits":0}
        super().__init__(db,registry=registry,quotas=quotas)
    def _init(self):
        # Separate schema version; no migration or implicit mutation of an R1 DB.
        with self.connect(snapshot=False) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS metadata (k TEXT PRIMARY KEY,v TEXT NOT NULL);
            """)
        with self.connect(True) as db:
            row=db.execute("SELECT v FROM metadata WHERE k='schema'").fetchone()
            if row is not None and row["v"]!=str(SCHEMA):raise ValueError("R2 refuses non-R2 database")
            if row is None:
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone():raise ValueError("existing unknown jobs schema")
                db.execute("INSERT INTO metadata VALUES('schema',?)",(str(SCHEMA),))
                db.execute("INSERT INTO metadata VALUES('quota_policy',?)",(canonical(asdict(self.quotas)).decode(),))
            else:
                q=db.execute("SELECT v FROM metadata WHERE k='quota_policy'").fetchone()
                if q is None or q["v"]!=canonical(asdict(self.quotas)).decode():raise ValueError("database quota policy mismatch")
        with self.connect(snapshot=False) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS circuits(
              namespace TEXT NOT NULL, sha TEXT NOT NULL, data BLOB NOT NULL,
              byte_count INTEGER NOT NULL, created_ns INTEGER NOT NULL,
              PRIMARY KEY(namespace,sha)
            );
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
              CHECK(state IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELLED')),
              FOREIGN KEY(namespace,circuit_sha) REFERENCES circuits(namespace,sha)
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
    @staticmethod
    def _payload_usage(db):
        jobs=db.execute("SELECT COALESCE(SUM(length(request)+result_bytes),0) AS n FROM jobs").fetchone()["n"]
        data=db.execute("SELECT COALESCE(SUM(length(data)),0) AS n FROM circuits").fetchone()["n"]
        return jobs+data
    def _blob(self,db,namespace,h):
        row=db.execute("SELECT rowid,byte_count,length(data) AS actual FROM circuits WHERE namespace=? AND sha=?",(namespace,h)).fetchone()
        if row is None or row["byte_count"]!=row["actual"] or not 1<=row["actual"]<=MAX_CIRCUIT_BYTES:raise ValueError("missing or malformed circuit blob")
        return row
    def _stream(self,db,row,m,capture=False,expected_width=None):
        tail=b""
        with db.blobopen("circuits","data",row["rowid"],readonly=True) as blob:
            def pieces():
                nonlocal tail
                remaining=row["byte_count"]
                while remaining:
                    a=blob.read(min(CHUNK,remaining))
                    if not a:raise ValueError("short circuit blob")
                    remaining-=len(a);tail=(tail+a[-128:])[-128:];yield a
            req,actual,n,raw=stream_hash(m,pieces(),capture=capture)
        self.work["circuit_blob_verifications"]+=1;self.work["circuit_blob_bytes_hashed"]+=n
        if n!=row["byte_count"]:raise ValueError("blob length mismatch")
        if expected_width is not None:
            suffix=b',"qubits":'+canonical(expected_width)+b',"version":"qos.circuit.v1"}'
            if not tail.endswith(suffix):raise ValueError("width metadata does not match canonical circuit")
        return req,actual,raw
    def _verify_request(self,row,*,capture=False,db=None):
        m=_loads(row["request"])
        if manifest_bytes(m)!=row["request"]:raise ValueError("noncanonical request manifest")
        if m["circuit_sha256"]!=row["circuit_sha"]:raise ValueError("manifest circuit mismatch")
        if (m["backend"],m["backend_identity"],m["shots"],m["batch_size"],m["namespace"])!=(row["backend"],row["backend_identity"],row["shots"],row["batch_size"],row["namespace"]):raise ValueError("mutable request metadata mismatch")
        if (m["estimated_resources"]["memory_bytes"],m["estimated_resources"]["work_units"])!=(row["estimated_memory"],row["estimated_work"]):raise ValueError("resource commitment mismatch")
        if db is None:
            with self.connect() as d:
                ob=self._blob(d,m["namespace"],m["circuit_sha256"]);rq,ch,raw=self._stream(d,ob,m,capture=capture,expected_width=row["qubits"])
        else:
            ob=self._blob(db,m["namespace"],m["circuit_sha256"]);rq,ch,raw=self._stream(db,ob,m,capture=capture,expected_width=row["qubits"])
        if rq!=row["request_sha"] or ch!=row["circuit_sha"]:raise ValueError("content-addressed immutable request integrity mismatch")
        if not capture:return m,None
        c=parse(json.loads(raw))
        if c.hash!=ch or c.qubits!=row["qubits"] or c.canonical_bytes!=raw:raise ValueError("validated circuit representation mismatch")
        return m,c
    def _request(self,row):return self._verify_request(row)[0]
    def _check_descriptor(self,obj,c):
        self.work["descriptor_structural_checks"]+=1
        if not same_descriptor(obj,c):raise ValueError("backend changed circuit descriptor")
    def _estimate(self,backend,circuit,shots):
        obj=circuit.json();backend.validate(obj);self._check_descriptor(obj,circuit)
        # Reuse the validated copy, but check independently after estimate.
        e=backend.estimate(obj,shots);self._check_descriptor(obj,circuit)
        if type(e)is not dict or set(e)!={"memory_bytes","work_units"}:raise ValueError("invalid backend resource estimate")
        for k,v in e.items():exact_integer(v,1,(1<<63)-1,k)
        return e
    def submit(self,namespace,circuit,*,backend,shots,seed=0,batch_size=256,require_verified=True):
        ns=valid_namespace(namespace);c=parse(circuit);q=self.quotas
        exact_integer(shots,1,q.max_shots,"shot quota");exact_integer(seed,0,(1<<63)-1,"seed");exact_integer(batch_size,1,q.max_batch_shots,"batch quota")
        if type(require_verified)is not bool:raise ValueError("verification policy type")
        if c.qubits>q.max_qubits_per_job or len(c.gates)>q.max_gates or (shots+batch_size-1)//batch_size>q.max_batches:raise ValueError("job capacity quota")
        reg=self.registry.get(backend);e=self._estimate(reg.backend,c,min(batch_size,shots))
        if e["memory_bytes"]>q.max_backend_batch_memory or e["memory_bytes"]>q.max_total_backend_memory or e["work_units"]>q.max_backend_batch_work:raise ValueError("backend admission budget")
        m={"version":"qos.job.v1","namespace":ns,"circuit_sha256":c.hash,"backend":backend,"backend_identity":reg.identity,
           "shots":shots,"seed":seed,"batch_size":batch_size,"require_verified":require_verified,"estimated_resources":e}
        mr=manifest_bytes(m);h,ch,n,_=stream_hash(m,[c.canonical_bytes]);assert ch==c.hash
        jid=uuid.uuid4().hex;ts=_now()
        with self.connect(True) as db:
            if db.execute("SELECT COUNT(*) AS n FROM jobs").fetchone()["n"]>=q.max_jobs:raise OverflowError("persistent job quota")
            if db.execute("SELECT COUNT(*) AS n FROM jobs WHERE namespace=? AND state IN ('QUEUED','RUNNING')",(ns,)).fetchone()["n"]>=q.max_active_per_namespace:raise OverflowError("namespace active job quota")
            old=db.execute("SELECT 1 FROM circuits WHERE namespace=? AND sha=?",(ns,ch)).fetchone()
            if old:
                ob=self._blob(db,ns,ch);req,actual,_=self._stream(db,ob,m)
                if actual!=ch or req!=h:raise ValueError("existing circuit object corrupt")
            extra=len(mr)+(0 if old else n)
            if self._payload_usage(db)+extra>q.max_total_payload_bytes:raise OverflowError("persistent payload quota")
            if not old:
                db.execute("INSERT INTO circuits(namespace,sha,data,byte_count,created_ns) VALUES(?,?,?,?,?)",(ns,ch,c.canonical_bytes,n,ts))
                self.work["unique_objects_inserted"]+=1
            else:self.work["dedup_insert_hits"]+=1
            db.execute("""INSERT INTO jobs(id,namespace,state,request,request_sha,circuit_sha,backend,backend_identity,qubits,shots,batch_size,
                       estimated_memory,estimated_work,created_ns,updated_ns) VALUES(?,?,'QUEUED',?,?,?,?,?,?,?,?,?,?,?,?)""",
                       (jid,ns,mr,h,ch,backend,reg.identity,c.qubits,shots,batch_size,e["memory_bytes"],e["work_units"],ts,ts))
            self._event(db,jid,"SUBMITTED",{"request_sha256":h,"circuit_sha256":ch,"backend_identity":reg.identity,"resources":e})
        return jid
    def storage_metrics(self,namespace):
        ns=valid_namespace(namespace)
        with self.connect() as db:
            o=db.execute("SELECT COUNT(*) AS n,COALESCE(SUM(length(data)),0) AS b FROM circuits WHERE namespace=?",(ns,)).fetchone()
            j=db.execute("SELECT COUNT(*) AS n,COALESCE(SUM(length(request)),0) AS b,COALESCE(SUM(result_bytes),0) AS r FROM jobs WHERE namespace=?",(ns,)).fetchone()
            return {"unique_circuits":o["n"],"circuit_bytes":o["b"],"jobs":j["n"],"manifest_bytes":j["b"],"result_bytes":j["r"],
                    "logical_payload_bytes":o["b"]+j["b"]+j["r"]}

    def run(self,namespace,job_id,*,max_batches=None):
        """Execute all or a bounded number of batches; return durable status.

        max_batches allows cooperative yield/resume without changing batch seeds.
        """
        if max_batches is not None:exact_integer(max_batches,1,self.quotas.max_batches,"worker batch cap")
        token=self._claim(namespace,job_id)
        if token is None:return self.status(namespace,job_id)
        q=self.quotas;done=0;typed=None;typed_identity=None
        try:
            while True:
                with self.connect(True) as db:
                    j=self._job(db,namespace,job_id);self._check_lease(j,token)
                    if self._cancel_if_requested(db,j):break
                    # Rehash the stored bytes every batch. Reuse typed IR only
                    # after a matching current blob/request commitment.
                    if typed is None:
                        r,c=self._verify_request(j,capture=True,db=db)
                        typed=c;typed_identity=(j["circuit_sha"],j["request_sha"]);self.work["execution_circuit_parses"]+=1
                    else:
                        r,_=self._verify_request(j,db=db)
                        if (j["circuit_sha"],j["request_sha"])!=typed_identity:raise ValueError("execution identity changed")
                        c=typed;self.work["execution_circuit_reuses"]+=1
                    backend=self._backend(j)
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
                self._check_descriptor(obj,c)
                rb=self._result_shape(result,c,count)
                if len(rb)>q.max_batch_result_bytes:raise OverflowError("batch result quota")
                x=c.json();copy_result=_loads(rb);vr=backend.verify(x,count,seed,copy_result)
                self._check_descriptor(x,c)
                if canonical(copy_result)!=rb:raise ValueError("verifier changed its inputs")
                vb=self._verify_shape(vr)
                if len(rb)+len(vb)>q.max_batch_result_bytes:raise OverflowError("batch payload quota")
                if r["require_verified"] and not vr["passed"]:raise ValueError("backend verification failed")
                with self.connect(True) as db:
                    j=self._job(db,namespace,job_id);self._check_lease(j,token)
                    if self._cancel_if_requested(db,j):break
                    if j["next_shot"]!=start or j["batches"]!=idx:raise RuntimeError("job progress changed")
                    self._verify_request(j,db=db)
                    if (j["circuit_sha"],j["request_sha"])!=typed_identity:raise ValueError("execution identity changed before commit")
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
            j=self._job(db,namespace,job_id);r,c=self._verify_request(j,capture=not compact,db=db)
            if c is not None:r={**r,"circuit":c.json()}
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
            j=self._job(db,namespace,job_id);r,c=self._verify_request(j,capture=True,db=db)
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
                obj=c.json();original=canonical(result);fresh=backend.verify(obj,expected_count,seed,result)
                self._check_descriptor(obj,c)
                if canonical(result)!=original:raise ValueError("audit backend changed result")
                self._verify_shape(fresh)
                if fresh!=vr or (r["require_verified"] and not fresh["passed"]):raise ValueError("backend receipt replay mismatch")
            start+=expected_count;size+=len(rb)+len(vb);verified+=int(vr["passed"]);independent+=int(vr["passed"]and vr["independent"])
        if start!=j["next_shot"] or size!=j["result_bytes"] or (j["state"]=="SUCCEEDED")!=(start==j["shots"]):raise ValueError("job progress integrity mismatch")
        if j["state"] in TERMINAL and last!=j["state"]:raise ValueError("terminal event mismatch")
        return {"passed":True,"job_id":job_id,"event_head_sha256":prev,"external_anchor_checked":expected_event_head is not None,
                "batches":len(batches),"shots":start,"backend_receipt_replayed":replay,"verified_batches":verified,"independently_verified_batches":independent,
                "scope":"durable integrity and optional backend verifier replay; not hardware or arbitrary quantum accuracy certification"}
