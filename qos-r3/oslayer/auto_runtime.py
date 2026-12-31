"""R3 persistent optimization-before-dispatch layer over unchanged R2.

Only trusted local optimizer engine objects can be constructed here. The
engine's independently verified checkpoint is sealed before it can become
an incumbent. Measurement job creation and dispatch provenance commit in
one SQLite transaction; optimizer retries cannot silently submit twice.
"""
from __future__ import annotations
from dataclasses import asdict
from pathlib import Path
import hashlib,json,sqlite3,shutil,time,uuid,sys
from contextlib import closing
from qos100k.oslayer.runtime import Quotas,_now
from qos100k.oslayer.ir import *
try:
    from qos100k.oslayer.runtime_r2 import RuntimeR2,manifest_bytes,stream_hash
except ImportError:
    from runtime_r2 import RuntimeR2,manifest_bytes,stream_hash

VERSION_R3="qos.auto-optimize.v1"
TERMINAL={"FAILED","CANCELLED","DISPATCHED"}
ENGINE_STATES={"converged","paused","budget"}
MAX_OPT_JOBS=128
MAX_OPT_ACTIVE=16
MAX_OPT_RUNNING=1
MAX_RECEIPT_BYTES=64*1024*1024
MAX_CHECKPOINT_BYTES=512*1024*1024
MAX_JOB_CHECKPOINT_BYTES=2*1024*1024*1024
MAX_CHECKPOINT_FILES=128
MAX_ROUNDS=64
MAX_NEW_PASSES=4096
MAX_SECONDS=3600

def _sha_file(p):
    h=hashlib.sha256()
    with Path(p).open("rb")as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def _load(b):return json.loads(b)
def metrics(c):
    return {"qubits":c.qubits,"gates":len(c.gates),"toffoli_like":c.toffoli_like,"measurement_count":len(c.measure),"measurement_sha256":digest(list(c.measure))}
def _better(a,b):
    # Width and ordered readout do not change automatically. Strict Pareto
    # improvement in static T-like and total instruction counts.
    return a.qubits==b.qubits and a.measure==b.measure and len(b.gates)<=len(a.gates) and b.toffoli_like<=a.toffoli_like and (len(b.gates)<len(a.gates)or b.toffoli_like<a.toffoli_like)

class CheckpointEngine:
    name="checkpoint-optimizer-v1"
    def __init__(self,registry=None):
        try:
            from ..optimizer import checkpoint_optimizer as module
        except ImportError:
            root=Path(__file__).resolve().parents[1]
            sys.path.insert(0,str(root/"optimizer"))
            import checkpoint_optimizer as module
        self.module=module;self.registry=registry
    def identity(self):return self.module.engine_identity(registry=self.registry)
    def semantics_identity(self):return self.module.semantics_identity()
    def run(self,circuit,db_path,*,max_new_passes,max_rounds,max_seconds):
        return self.module.run(circuit,db_path,max_new_passes=max_new_passes,max_rounds=max_rounds,max_seconds=max_seconds,registry=self.registry)
    def verify_selection(self,source,candidate,receipt,*,db_path):
        return self.module.verify_selection(source,candidate,receipt,db_path=db_path,registry=self.registry)

class R3MeasurementRuntime(RuntimeR2):
    @staticmethod
    def _payload_usage(db):
        base=RuntimeR2._payload_usage(db)
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='optimizer_jobs'").fetchone():
            base+=db.execute("SELECT COALESCE(SUM(length(request)+COALESCE(length(receipt),0)),0) AS n FROM optimizer_jobs").fetchone()["n"]
        return base

class AutoRuntime:
    def __init__(self,db,checkpoint_root,*,runtime=None,engine=None,quotas=Quotas()):
        self.runtime=runtime if runtime is not None else R3MeasurementRuntime(db,quotas=quotas)
        if Path(db).resolve()!=self.runtime.db.resolve():raise ValueError("optimizer and R2 runtime database must match")
        self.db=self.runtime.db;self.root=Path(checkpoint_root).resolve();self.root.mkdir(parents=True,exist_ok=True)
        self.engine=engine if engine is not None else CheckpointEngine()
        self._identity();self._init()
    def _identity(self):
        h=self.engine.identity()
        if not is_sha(h)or type(self.engine.name)is not str or not self.engine.name:raise ValueError("invalid optimizer identity")
        return h
    def _init(self):
        with self.runtime.connect(snapshot=False)as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS optimizer_jobs(
              id TEXT PRIMARY KEY, namespace TEXT NOT NULL, state TEXT NOT NULL,
              request BLOB NOT NULL, request_sha TEXT NOT NULL, engine_identity TEXT NOT NULL,
              source_sha TEXT NOT NULL, best_sha TEXT, receipt BLOB, receipt_sha TEXT,
              checkpoint_file TEXT, checkpoint_sha TEXT, history_sha TEXT,
              pass_records INTEGER NOT NULL DEFAULT 0,
              lease TEXT, expires_ns INTEGER, cancel_requested INTEGER NOT NULL DEFAULT 0,
              dispatch_job_id TEXT REFERENCES jobs(id), failure TEXT, created_ns INTEGER NOT NULL, updated_ns INTEGER NOT NULL,
              CHECK(state IN ('QUEUED','RUNNING','PAUSED','VERIFIED','BUDGET','FAILED','CANCELLED','DISPATCHED')),
              FOREIGN KEY(namespace,source_sha) REFERENCES circuits(namespace,sha),
              FOREIGN KEY(namespace,best_sha) REFERENCES circuits(namespace,sha)
            );
            CREATE TABLE IF NOT EXISTS optimizer_events(
              job_id TEXT NOT NULL REFERENCES optimizer_jobs(id), seq INTEGER NOT NULL,
              time_ns INTEGER NOT NULL, kind TEXT NOT NULL, payload BLOB NOT NULL,
              prev_sha TEXT NOT NULL,event_sha TEXT NOT NULL,PRIMARY KEY(job_id,seq)
            );
            CREATE INDEX IF NOT EXISTS optimizer_namespace ON optimizer_jobs(namespace,state);
            """)
    @staticmethod
    def _row(db,ns,jid):
        valid_namespace(ns);valid_job_id(jid)
        r=db.execute("SELECT * FROM optimizer_jobs WHERE id=? AND namespace=?",(jid,ns)).fetchone()
        if r is None:raise KeyError("optimizer job not found in namespace")
        return r
    @staticmethod
    def _event(db,jid,kind,payload):
        p=db.execute("SELECT seq,event_sha FROM optimizer_events WHERE job_id=? ORDER BY seq DESC LIMIT 1",(jid,)).fetchone()
        seq=0 if p is None else p["seq"]+1;prev="0"*64 if p is None else p["event_sha"];ts=_now()
        e={"job_id":jid,"seq":seq,"time_ns":ts,"kind":kind,"payload":payload,"prev_sha256":prev};h=digest(e)
        db.execute("INSERT INTO optimizer_events VALUES(?,?,?,?,?,?,?)",(jid,seq,ts,kind,canonical(payload),prev,h))
        return h
    def _request(self,r):
        m=_load(r["request"])
        if canonical(m)!=r["request"] or sha_bytes(r["request"])!=r["request_sha"]:raise ValueError("optimizer request integrity")
        if type(m)is not dict or set(m)!={"version","namespace","source_sha256","engine","engine_identity","backend","backend_identity","shots","seed","batch_size","max_rounds","require_verified","adopted_from"} or m["version"]!=VERSION_R3:
            raise ValueError("optimizer request ABI")
        if (m["namespace"],m["source_sha256"],m["engine_identity"])!=(r["namespace"],r["source_sha"],r["engine_identity"]):raise ValueError("optimizer metadata mismatch")
        if m["require_verified"] is not True:raise ValueError("automatic dispatch requires verified backend")
        return m
    def _load_circuit(self,db,ns,h,*,capture=True):
        row=self.runtime._blob(db,ns,h);d=hashlib.sha256();raw=bytearray() if capture else None;n=0
        with db.blobopen("circuits","data",row["rowid"],readonly=True)as blob:
            remaining=row["byte_count"]
            while remaining:
                b=blob.read(min(1024*1024,remaining))
                if not b:raise ValueError("optimizer circuit short read")
                remaining-=len(b);n+=len(b);d.update(b)
                if raw is not None:raw.extend(b)
        if d.hexdigest()!=h or n!=row["byte_count"]:raise ValueError("optimizer circuit blob integrity")
        if not capture:return None
        c=parse(json.loads(raw))
        if c.hash!=h or c.canonical_bytes!=raw:raise ValueError("optimizer canonical circuit mismatch")
        return c
    def _r3_payload(self,db):
        extra=db.execute("SELECT COALESCE(SUM(length(request)+COALESCE(length(receipt),0)),0) AS n FROM optimizer_jobs").fetchone()["n"]
        return RuntimeR2._payload_usage(db)+extra
    def _upsert_circuit(self,db,ns,c):
        found=db.execute("SELECT 1 FROM circuits WHERE namespace=? AND sha=?",(ns,c.hash)).fetchone()
        if found:self._load_circuit(db,ns,c.hash,capture=False);return
        if self._r3_payload(db)+len(c.canonical_bytes)>self.runtime.quotas.max_total_payload_bytes:raise OverflowError("optimizer content quota")
        db.execute("INSERT INTO circuits(namespace,sha,data,byte_count,created_ns) VALUES(?,?,?,?,?)",(ns,c.hash,c.canonical_bytes,len(c.canonical_bytes),_now()))
    def _receipt(self,r):
        if r["receipt"] is None:
            if any(r[k]is not None for k in ("receipt_sha","best_sha","checkpoint_file","checkpoint_sha","history_sha"))or r["pass_records"]!=0:raise ValueError("incoherent empty checkpoint")
            return None
        a=_load(r["receipt"]);validate_json_result(a)
        if canonical(a)!=r["receipt"]or sha_bytes(r["receipt"])!=r["receipt_sha"]:raise ValueError("optimizer receipt integrity")
        if a["best_sha256"]!=r["best_sha"]or a["source_sha256"]!=r["source_sha"]or len(a["records"])!=r["pass_records"]or digest(a["records"])!=r["history_sha"]:raise ValueError("optimizer checkpoint metadata mismatch")
        return a
    def _jobpath(self,jid,filename=None):
        valid_job_id(jid);p=self.root/jid
        if p.exists()and p.is_symlink():raise ValueError("checkpoint directory symlink")
        p.mkdir(exist_ok=True,parents=True)
        p=p.resolve()
        if p.parent!=self.root:raise ValueError("checkpoint path escapes root")
        if filename is None:return p
        if type(filename)is not str or len(filename)>80 or Path(filename).name!=filename or not filename.endswith(".sqlite") or not filename.startswith(("attempt-","sealed-","verify-")):
            raise ValueError("checkpoint file name")
        q=p/filename
        if q.is_symlink():raise ValueError("checkpoint symlink")
        return q
    def _check_checkpoint(self,r):
        if not r["checkpoint_file"] or not is_sha(r["checkpoint_sha"]):raise ValueError("missing checkpoint anchor")
        p=self._jobpath(r["id"],r["checkpoint_file"])
        if not p.is_file()or p.stat().st_size>MAX_CHECKPOINT_BYTES or _sha_file(p)!=r["checkpoint_sha"]:raise ValueError("sealed optimizer checkpoint changed")
        # A sealed backup has no live WAL/SHM sidecars.
        if any(Path(str(p)+s).exists()for s in ("-wal","-shm","-journal")):raise ValueError("unexpected sealed checkpoint sidecar")
        return p
    def _file_budget(self,jid,additional=0):
        p=self._jobpath(jid);files=list(p.iterdir())
        if any(x.is_symlink()or not x.is_file()for x in files):raise ValueError("unexpected checkpoint filesystem object")
        if len(files)>=MAX_CHECKPOINT_FILES or sum(x.stat().st_size for x in files)+additional>MAX_JOB_CHECKPOINT_BYTES:raise OverflowError("optimizer checkpoint storage quota")
    def submit(self,namespace,circuit,*,backend,shots,seed=0,batch_size=256,max_rounds=4):
        ns=valid_namespace(namespace);c=parse(circuit);q=self.runtime.quotas
        exact_integer(shots,1,q.max_shots,"shot quota");exact_integer(seed,0,(1<<63)-1,"seed");exact_integer(batch_size,1,q.max_batch_shots,"batch quota");exact_integer(max_rounds,1,MAX_ROUNDS,"optimizer round cap")
        if c.qubits>q.max_qubits_per_job or len(c.gates)>q.max_gates or (shots+batch_size-1)//batch_size>q.max_batches:raise ValueError("job capacity quota")
        reg=self.runtime.registry.get(backend);engine_id=self._identity()
        # Validate source backend support before running optimizer. Resource
        # estimates are rechecked on exact selected candidate at dispatch.
        original=c.json();reg.backend.validate(original);self.runtime._check_descriptor(original,c)
        m={"version":VERSION_R3,"namespace":ns,"source_sha256":c.hash,"engine":self.engine.name,"engine_identity":engine_id,
           "backend":backend,"backend_identity":reg.identity,"shots":shots,"seed":seed,"batch_size":batch_size,"max_rounds":max_rounds,"require_verified":True,"adopted_from":None}
        raw=canonical(m);h=sha_bytes(raw);jid=uuid.uuid4().hex;ts=_now()
        with self.runtime.connect(True)as db:
            if db.execute("SELECT COUNT(*) AS n FROM optimizer_jobs").fetchone()["n"]>=MAX_OPT_JOBS:raise OverflowError("optimizer persistent job quota")
            if db.execute("SELECT COUNT(*) AS n FROM optimizer_jobs WHERE namespace=? AND state NOT IN ('FAILED','CANCELLED','DISPATCHED')",(ns,)).fetchone()["n"]>=MAX_OPT_ACTIVE:raise OverflowError("optimizer namespace quota")
            self._upsert_circuit(db,ns,c)
            if self._r3_payload(db)+len(raw)>q.max_total_payload_bytes:raise OverflowError("optimizer request payload quota")
            db.execute("INSERT INTO optimizer_jobs(id,namespace,state,request,request_sha,engine_identity,source_sha,created_ns,updated_ns) VALUES(?,?,'QUEUED',?,?,?,?,?,?)",(jid,ns,raw,h,engine_id,c.hash,ts,ts))
            self._event(db,jid,"SUBMITTED",{"request_sha256":h,"source_sha256":c.hash,"engine_identity":engine_id,"backend_identity":reg.identity})
        return jid
    def status(self,ns,jid):
        with self.runtime.connect()as db:
            r=self._row(db,ns,jid);m=self._request(r);self._load_circuit(db,ns,r["source_sha"],capture=False);proof=self._receipt(r)
            if proof is not None:self._load_circuit(db,ns,r["best_sha"],capture=False);self._check_checkpoint(r)
            return {"optimizer_job_id":jid,"namespace":ns,"state":r["state"],"request_sha256":r["request_sha"],"source_sha256":r["source_sha"],"best_sha256":r["best_sha"],
                    "engine_identity":r["engine_identity"],"pass_records":r["pass_records"],"receipt_sha256":r["receipt_sha"],"checkpoint_sha256":r["checkpoint_sha"],
                    "optimizer_state":None if proof is None else proof["state"],"upgrade_pending":bool(proof is not None and proof.get("engine_identity")!=m["engine_identity"]),"dispatch_job_id":r["dispatch_job_id"],"cancel_requested":bool(r["cancel_requested"]),"failure":r["failure"],
                    "backend":m["backend"],"require_verified":True}
    def cancel(self,ns,jid):
        with self.runtime.connect(True)as db:
            r=self._row(db,ns,jid)
            if r["state"] in TERMINAL:return r["state"]
            if not r["cancel_requested"]:
                state="RUNNING" if r["state"]=="RUNNING" else "CANCELLED"
                db.execute("UPDATE optimizer_jobs SET cancel_requested=1,state=?,updated_ns=? WHERE id=?",(state,_now(),jid))
                self._event(db,jid,"CANCEL_REQUESTED",{"new_state":state,"committed_best":r["best_sha"]})
                if state=="CANCELLED":self._event(db,jid,"CANCELLED",{"committed_best":r["best_sha"]})
            return "RUNNING" if r["state"]=="RUNNING" else "CANCELLED"
    def recover_stale(self,ns,jid):
        with self.runtime.connect(True)as db:
            r=self._row(db,ns,jid)
            if r["state"]!="RUNNING"or not r["expires_ns"]or r["expires_ns"]>_now():raise ValueError("optimizer lease not stale")
            state="CANCELLED" if r["cancel_requested"] else "PAUSED" if r["receipt"] is not None else "QUEUED"
            db.execute("UPDATE optimizer_jobs SET state=?,lease=NULL,expires_ns=NULL,updated_ns=? WHERE id=?",(state,_now(),jid))
            self._event(db,jid,"STALE_REVOKED",{"new_state":state,"committed_best":r["best_sha"],"checkpoint_sha256":r["checkpoint_sha"]})
            if state=="CANCELLED":self._event(db,jid,"CANCELLED",{"committed_best":r["best_sha"]})
            return state
    def _claim(self,ns,jid,max_new_passes,max_seconds):
        exact_integer(max_new_passes,1,MAX_NEW_PASSES,"optimizer pass cap");exact_integer(max_seconds,1,MAX_SECONDS,"optimizer time cap")
        with self.runtime.connect(True)as db:
            r=self._row(db,ns,jid);m=self._request(r)
            if r["state"] in TERMINAL or r["state"]=="VERIFIED":return None
            if r["state"] not in ("QUEUED","PAUSED","BUDGET"):raise RuntimeError("optimizer already running")
            if self._identity()!=r["engine_identity"]or self.engine.name!=m["engine"]:raise ValueError("optimizer implementation identity changed; no silent resume")
            if self.runtime.registry.get(m["backend"]).identity!=m["backend_identity"]:raise ValueError("backend implementation identity changed")
            if db.execute("SELECT COUNT(*) AS n FROM optimizer_jobs WHERE state='RUNNING'").fetchone()["n"]>=MAX_OPT_RUNNING:raise OverflowError("optimizer resource lease unavailable")
            source=self._load_circuit(db,ns,r["source_sha"]);previous=self._receipt(r)
            sealed=self._check_checkpoint(r)if previous is not None else None
            self._file_budget(jid,sealed.stat().st_size if sealed else 0)
            token=uuid.uuid4().hex;ts=_now();attempt=self._jobpath(jid,"attempt-"+token+".sqlite")
            if attempt.exists():raise ValueError("optimizer attempt path already exists")
            if sealed is not None:
                shutil.copyfile(sealed,attempt)
                if _sha_file(attempt)!=r["checkpoint_sha"]:raise ValueError("copied checkpoint mismatch")
            db.execute("UPDATE optimizer_jobs SET state='RUNNING',lease=?,expires_ns=?,updated_ns=? WHERE id=?",(token,ts+(max_seconds+120)*10**9,ts,jid))
            self._event(db,jid,"CLAIMED",{"max_new_passes":max_new_passes,"max_seconds":max_seconds,"max_rounds":m["max_rounds"],
                                         "prior_best":r["best_sha"],"prior_checkpoint_sha256":r["checkpoint_sha"],"attempt":attempt.name})
            prior_best=self._load_circuit(db,ns,r["best_sha"])if previous is not None else None
            return token,m,source,previous,prior_best,attempt
    @staticmethod
    def _lease(r,token):
        if r["state"]!="RUNNING"or r["lease"]!=token or r["expires_ns"]<=_now():raise RuntimeError("optimizer worker lease revoked/expired")
    def _cancel_running(self,db,r):
        if not r["cancel_requested"]:return False
        db.execute("UPDATE optimizer_jobs SET state='CANCELLED',lease=NULL,expires_ns=NULL,updated_ns=? WHERE id=?",(_now(),r["id"]))
        self._event(db,r["id"],"CANCELLED",{"committed_best":r["best_sha"]});return True
    def _verify_selection(self,source,candidate,receipt,checkpoint,previous=None,prior_best=None):
        validate_json_result(receipt)
        if type(receipt)is not dict or receipt.get("passed") is not True or receipt.get("source_sha256")!=source.hash or receipt.get("best_sha256")!=candidate.hash or receipt.get("state")not in ENGINE_STATES or type(receipt.get("records"))is not list:
            raise ValueError("optimizer selection receipt ABI or identity mismatch")
        if receipt.get("engine_identity")!=self._identity():raise ValueError("selection receipt does not bind current engine")
        if callable(getattr(self.engine,"semantics_identity",None)) and receipt.get("semantics")!=self.engine.semantics_identity():raise ValueError("selection proof semantics changed")
        records=receipt["records"]
        if "blocked_passes" in receipt and (type(receipt["blocked_passes"])is not list or (receipt["state"]=="converged" and receipt["blocked_passes"])):raise ValueError("optimizer blocked pass state")
        if "pending_passes" in receipt and (type(receipt["pending_passes"])is not list or (receipt["state"]=="converged"and receipt["pending_passes"])):raise ValueError("optimizer pending pass state")
        if len(records)>MAX_NEW_PASSES*MAX_ROUNDS:raise OverflowError("optimizer record quota")
        if previous is not None:
            p=previous["records"]
            if len(records)<len(p)or canonical(records[:len(p)])!=canonical(p):raise ValueError("optimizer history rollback/divergence")
            if len(records)==len(p)and receipt["best_sha256"]!=previous["best_sha256"]:raise ValueError("incumbent changed with no new pass")
        if source.hash!=candidate.hash and not _better(source,candidate):raise ValueError("optimizer candidate not strictly Pareto-better than source")
        if prior_best is not None and prior_best.hash!=candidate.hash and not _better(prior_best,candidate):raise ValueError("optimizer incumbent regression")
        if source.qubits!=candidate.qubits or source.measure!=candidate.measure:raise ValueError("optimizer measurement ABI drift")
        a=source.json();b=candidate.json();proof=canonical(receipt)
        cp=Path(checkpoint);original=_sha_file(cp);tmp=cp.with_name("verify-"+uuid.uuid4().hex+".sqlite")
        self._file_budget(cp.parent.name,cp.stat().st_size)
        try:
            shutil.copyfile(cp,tmp)
            if _sha_file(tmp)!=original:raise ValueError("verification snapshot mismatch")
            if self.engine.verify_selection(a,b,receipt,db_path=tmp)is not True:
                raise ValueError("independent optimizer selection verification failed")
            if _sha_file(cp)!=original:raise ValueError("sealed checkpoint changed during verification")
            self.runtime._check_descriptor(a,source);self.runtime._check_descriptor(b,candidate)
            if canonical(receipt)!=proof:raise ValueError("optimizer verifier mutated receipt")
            return proof
        finally:
            for f in (tmp,Path(str(tmp)+"-wal"),Path(str(tmp)+"-shm"),Path(str(tmp)+"-journal")):
                if f.is_file()and not f.is_symlink():f.unlink(missing_ok=True)
    def _seal(self,jid,attempt,token):
        if not attempt.is_file()or attempt.is_symlink()or attempt.stat().st_size>MAX_CHECKPOINT_BYTES:raise ValueError("optimizer checkpoint missing or too large")
        self._file_budget(jid,attempt.stat().st_size)
        sealed=self._jobpath(jid,"sealed-"+token+".sqlite")
        if sealed.exists():raise ValueError("sealed checkpoint already exists")
        try:
            with closing(sqlite3.connect(str(attempt.resolve())))as a,closing(sqlite3.connect(str(sealed)))as b:
                a.backup(b);b.commit()
            if sealed.stat().st_size>MAX_CHECKPOINT_BYTES:raise OverflowError("sealed checkpoint byte cap")
            if any(Path(str(sealed)+s).exists()for s in ("-wal","-shm","-journal")):raise ValueError("sealed checkpoint sidecar")
            return sealed,_sha_file(sealed)
        except BaseException:
            sealed.unlink(missing_ok=True)
            raise
    def run(self,ns,jid,*,max_new_passes=64,max_seconds=120):
        self.audit(ns,jid,reverify=False)
        claim=self._claim(ns,jid,max_new_passes,max_seconds)
        if claim is None:return self.status(ns,jid)
        token,m,source,previous,prior_best,attempt=claim
        try:
            a=source.json();out=self.engine.run(a,attempt,max_new_passes=max_new_passes,max_rounds=m["max_rounds"],max_seconds=max_seconds)
            self.runtime._check_descriptor(a,source)
            if self._identity()!=m["engine_identity"]:raise ValueError("optimizer identity changed during execution")
            if type(out)is not dict or not {"circuit","receipt"}<=set(out):raise ValueError("optimizer response ABI")
            candidate=parse(out["circuit"]);receipt=out["receipt"]
            sealed,ch=self._seal(jid,attempt,token)
            raw=self._verify_selection(source,candidate,receipt,sealed,previous,prior_best)
            if _sha_file(sealed)!=ch:raise ValueError("optimizer verifier mutated checkpoint")
            if len(raw)>MAX_RECEIPT_BYTES:raise OverflowError("optimizer receipt quota")
            rh=sha_bytes(raw);history=digest(receipt["records"]);state={"paused":"PAUSED","budget":"BUDGET","converged":"VERIFIED"}[receipt["state"]]
            with self.runtime.connect(True)as db:
                r=self._row(db,ns,jid);self._lease(r,token)
                if not self._cancel_running(db,r):
                    self._request(r);self._load_circuit(db,ns,r["source_sha"],capture=False)
                    old=self._receipt(r)
                    if old!=previous:raise ValueError("prior optimizer receipt changed before commit")
                    if self._identity()!=r["engine_identity"]or _sha_file(sealed)!=ch:raise ValueError("optimizer source/checkpoint changed before commit")
                    self._upsert_circuit(db,ns,candidate)
                    if self._r3_payload(db)+len(raw)-(len(r["receipt"])if r["receipt"]else 0)>self.runtime.quotas.max_total_payload_bytes:raise OverflowError("optimizer receipt payload quota")
                    db.execute("""UPDATE optimizer_jobs SET state=?,best_sha=?,receipt=?,receipt_sha=?,checkpoint_file=?,checkpoint_sha=?,history_sha=?,pass_records=?,
                                  lease=NULL,expires_ns=NULL,updated_ns=? WHERE id=?""",
                               (state,candidate.hash,raw,rh,sealed.name,ch,history,len(receipt["records"]),_now(),jid))
                    self._event(db,jid,"VERIFIED_CHECKPOINT",{"state":state,"best_sha256":candidate.hash,"source_sha256":source.hash,"receipt_sha256":rh,
                                  "checkpoint_sha256":ch,"history_sha256":history,"pass_records":len(receipt["records"]),"metrics":metrics(candidate)})
            # Remove only this service-created temporary attempt after sealing
            # and committing; retain sealed historical checkpoints.
            for f in (attempt,Path(str(attempt)+"-wal"),Path(str(attempt)+"-shm"),Path(str(attempt)+"-journal")):
                if f.is_file()and not f.is_symlink():f.unlink(missing_ok=True)
        except Exception as e:
            with self.runtime.connect(True)as db:
                r=self._row(db,ns,jid)
                if r["state"]=="RUNNING"and r["lease"]==token:
                    if not self._cancel_running(db,r):
                        failure=type(e).__name__+": "+str(e)[:512]
                        db.execute("UPDATE optimizer_jobs SET state='FAILED',failure=?,lease=NULL,expires_ns=NULL,updated_ns=? WHERE id=?",(failure,_now(),jid))
                        self._event(db,jid,"FAILED",{"failure":failure,"committed_best":r["best_sha"]})
                else:raise
        return self.status(ns,jid)
    def adopt(self,ns,jid,*,max_rounds=None):
        """Explicit fork onto the current engine/portfolio, retaining lineage.

        Old job and its sealed checkpoint remain unchanged. Same-engine
        budget extension independently replays the prior proof; a changed
        portfolio may only retain an anchored same-semantics checkpoint in
        PAUSED state until the new engine resumes and re-verifies the chain.
        """
        anchor=self.audit(ns,jid,reverify=False)
        with self.runtime.connect()as db:
            old=self._row(db,ns,jid);m=self._request(old);a=self._receipt(old)
            if old["state"]not in ("PAUSED","BUDGET","VERIFIED","DISPATCHED")or a is None:raise ValueError("no adoptable verified checkpoint")
            source=self._load_circuit(db,ns,old["source_sha"]);best=self._load_circuit(db,ns,old["best_sha"]);sealed=self._check_checkpoint(old)
            old_pin=(old["request_sha"],old["receipt_sha"],old["checkpoint_sha"],old["history_sha"],old["best_sha"],old["pass_records"])
        engine_identity=self._identity();rounds=m["max_rounds"]if max_rounds is None else exact_integer(max_rounds,m["max_rounds"],MAX_ROUNDS,"adopted round cap")
        if engine_identity==m["engine_identity"]and rounds==m["max_rounds"]:raise ValueError("same engine and round policy; resume original job instead")
        if self.runtime.registry.get(m["backend"]).identity!=m["backend_identity"]:raise ValueError("backend implementation identity changed; no silent adoption")
        # A portfolio upgrade cannot re-label an old registry receipt as a
        # current-engine proof. Preserve its externally validated checkpoint
        # anchor and exact history; current engine must resume and independently
        # verify the whole chain before measurement admission.
        same_engine=(engine_identity==m["engine_identity"])
        if same_engine:self._verify_selection(source,best,a,sealed)
        else:
            if a.get("engine_identity")!=m["engine_identity"] or not callable(getattr(self.engine,"semantics_identity",None)) or a.get("semantics")!=self.engine.semantics_identity():
                raise ValueError("previous proof semantics incompatible with current optimizer")
        new=uuid.uuid4().hex;ts=_now();p=self._jobpath(new,"sealed-"+uuid.uuid4().hex+".sqlite")
        self._file_budget(new,sealed.stat().st_size)
        if p.exists():raise ValueError("adoption checkpoint path collision")
        shutil.copyfile(sealed,p)
        if _sha_file(p)!=old_pin[2]:p.unlink(missing_ok=True);raise ValueError("adoption snapshot mismatch")
        adopted={"optimizer_job_id":jid,"request_sha256":old_pin[0],"receipt_sha256":old_pin[1],"checkpoint_sha256":old_pin[2],"history_sha256":old_pin[3],
                 "best_sha256":old_pin[4],"pass_records":old_pin[5],"event_head_sha256":anchor["event_head_sha256"],"previous_engine_identity":m["engine_identity"]}
        req={**m,"engine":self.engine.name,"engine_identity":engine_identity,"max_rounds":rounds,"adopted_from":adopted};raw=canonical(req);h=sha_bytes(raw);proof=canonical(a)
        try:
            with self.runtime.connect(True)as db:
                old=self._row(db,ns,jid)
                if (old["request_sha"],old["receipt_sha"],old["checkpoint_sha"],old["history_sha"],old["best_sha"],old["pass_records"])!=old_pin or old["state"]not in ("PAUSED","BUDGET","VERIFIED","DISPATCHED"):raise ValueError("prior optimizer checkpoint changed during adoption")
                last=db.execute("SELECT event_sha FROM optimizer_events WHERE job_id=? ORDER BY seq DESC LIMIT 1",(jid,)).fetchone()
                if last is None or last["event_sha"]!=anchor["event_head_sha256"]:raise ValueError("prior optimizer events changed during adoption")
                if self._identity()!=engine_identity or _sha_file(p)!=old_pin[2]:raise ValueError("adoption engine/checkpoint changed")
                if db.execute("SELECT COUNT(*) AS n FROM optimizer_jobs").fetchone()["n"]>=MAX_OPT_JOBS:raise OverflowError("optimizer persistent job quota")
                if db.execute("SELECT COUNT(*) AS n FROM optimizer_jobs WHERE namespace=? AND state NOT IN ('FAILED','CANCELLED','DISPATCHED')",(ns,)).fetchone()["n"]>=MAX_OPT_ACTIVE:raise OverflowError("optimizer namespace quota")
                self._load_circuit(db,ns,source.hash,capture=False);self._load_circuit(db,ns,best.hash,capture=False)
                if self._r3_payload(db)+len(raw)+len(proof)>self.runtime.quotas.max_total_payload_bytes:raise OverflowError("adoption payload quota")
                db.execute("""INSERT INTO optimizer_jobs(id,namespace,state,request,request_sha,engine_identity,source_sha,best_sha,receipt,receipt_sha,checkpoint_file,
                         checkpoint_sha,history_sha,pass_records,created_ns,updated_ns) VALUES(?,?,'PAUSED',?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                           (new,ns,raw,h,engine_identity,source.hash,best.hash,proof,old_pin[1],p.name,old_pin[2],old_pin[3],old_pin[5],ts,ts))
                self._event(db,new,"SUBMITTED",{"request_sha256":h,"source_sha256":source.hash,"engine_identity":engine_identity,"backend_identity":m["backend_identity"]})
                self._event(db,new,"ADOPTED",{"adopted_from":adopted,"current_engine_identity":engine_identity,"prior_receipt_anchor_preserved":True,"current_engine_reverified":same_engine})
        except BaseException:
            p.unlink(missing_ok=True)
            raise
        return self.status(ns,new)
    def _dispatch_existing(self,db,r):
        j=self.runtime._job(db,r["namespace"],r["dispatch_job_id"])
        m=self._request(r);rr=self.runtime._request(j)
        if (j["circuit_sha"],j["backend"],j["backend_identity"],j["shots"],j["batch_size"],rr["seed"],rr["require_verified"])!=(r["best_sha"],m["backend"],m["backend_identity"],m["shots"],m["batch_size"],m["seed"],True):
            raise ValueError("optimizer dispatch link integrity")
        return j
    def dispatch(self,ns,jid,*,allow_verified_best=False):
        if type(allow_verified_best)is not bool:raise ValueError("invalid dispatch policy")
        integrity=self.audit(ns,jid,reverify=False)
        with self.runtime.connect()as db:
            r=self._row(db,ns,jid);m=self._request(r)
            if r["state"]=="DISPATCHED":
                self._dispatch_existing(db,r);existing=r["dispatch_job_id"]
                return {"optimizer":self.status(ns,jid),"measurement":self.runtime.status(ns,existing),"idempotent":True}
            if r["state"]!="VERIFIED"and not(allow_verified_best and r["state"]=="PAUSED"):
                raise ValueError("optimizer has no converged selection; only converged or explicitly verified paused selection may dispatch; budget/refusal remains blocked")
            receipt=self._receipt(r)
            if receipt is None:raise ValueError("no verified optimizer incumbent")
            if receipt.get("blocked_passes"):raise ValueError("blocked optimizer passes prohibit dispatch")
            if receipt.get("engine_identity")!=m["engine_identity"]:raise ValueError("adopted portfolio must resume and verify current proof before dispatch")
            if receipt["state"]!="converged"and not(allow_verified_best and receipt["state"]=="paused"):raise ValueError("budget/refusal or unverified state cannot dispatch")
            source=self._load_circuit(db,ns,r["source_sha"]);candidate=self._load_circuit(db,ns,r["best_sha"]);sealed=self._check_checkpoint(r)
            pinned=(r["request_sha"],r["receipt_sha"],r["checkpoint_sha"],r["best_sha"],r["state"])
        # Independent final proof replay before any measurement job creation.
        if self._identity()!=m["engine_identity"]:raise ValueError("optimizer implementation identity changed")
        self._verify_selection(source,candidate,receipt,sealed)
        reg=self.runtime.registry.get(m["backend"])
        if reg.identity!=m["backend_identity"]:raise ValueError("backend implementation identity changed")
        q=self.runtime.quotas
        e=self.runtime._estimate(reg.backend,candidate,min(m["batch_size"],m["shots"]))
        if candidate.qubits>q.max_qubits_per_job or len(candidate.gates)>q.max_gates or e["memory_bytes"]>q.max_backend_batch_memory or e["memory_bytes"]>q.max_total_backend_memory or e["work_units"]>q.max_backend_batch_work:
            raise ValueError("selected backend admission budget")
        # EXACT R2 request ABI and streaming request SHA. No fake batch
        # records or changed RNG; only selected verified circuit is submitted.
        job_manifest={"version":"qos.job.v1","namespace":ns,"circuit_sha256":candidate.hash,"backend":m["backend"],"backend_identity":reg.identity,
                      "shots":m["shots"],"seed":m["seed"],"batch_size":m["batch_size"],"require_verified":True,"estimated_resources":e}
        raw=manifest_bytes(job_manifest);jobsha,ch,_,_=stream_hash(job_manifest,[candidate.canonical_bytes])
        if ch!=candidate.hash:raise ValueError("selected request commitment")
        new=uuid.uuid4().hex;ts=_now();idempotent=False
        with self.runtime.connect(True)as db:
            r=self._row(db,ns,jid)
            if r["state"]=="DISPATCHED":
                self._dispatch_existing(db,r);new=r["dispatch_job_id"];idempotent=True
            else:
                if (r["request_sha"],r["receipt_sha"],r["checkpoint_sha"],r["best_sha"],r["state"])!=pinned:raise ValueError("optimizer checkpoint changed during dispatch")
                head=db.execute("SELECT event_sha FROM optimizer_events WHERE job_id=? ORDER BY seq DESC LIMIT 1",(jid,)).fetchone()
                if head is None or head["event_sha"]!=integrity["event_head_sha256"]:raise ValueError("optimizer events changed during dispatch")
                if r["cancel_requested"]:raise ValueError("optimizer cancel requested")
                self._request(r);self._receipt(r);self._check_checkpoint(r)
                self._load_circuit(db,ns,r["source_sha"],capture=False);self._load_circuit(db,ns,r["best_sha"],capture=False)
                if self._identity()!=r["engine_identity"]or self.runtime.registry.get(m["backend"]).identity!=reg.identity:raise ValueError("implementation changed before dispatch")
                if db.execute("SELECT COUNT(*) AS n FROM jobs").fetchone()["n"]>=q.max_jobs:raise OverflowError("R2 persistent job quota")
                if db.execute("SELECT COUNT(*) AS n FROM jobs WHERE namespace=? AND state IN ('QUEUED','RUNNING')",(ns,)).fetchone()["n"]>=q.max_active_per_namespace:raise OverflowError("R2 active namespace quota")
                if self._r3_payload(db)+len(raw)>q.max_total_payload_bytes:raise OverflowError("R3 dispatch payload quota")
                # Candidate already exists as immutable namespaced R2 circuit.
                # This transaction also binds the optimization receipt, so a
                # crash cannot leave a submitted orphan or duplicate dispatch.
                db.execute("""INSERT INTO jobs(id,namespace,state,request,request_sha,circuit_sha,backend,backend_identity,qubits,shots,batch_size,
                       estimated_memory,estimated_work,created_ns,updated_ns) VALUES(?,?,'QUEUED',?,?,?,?,?,?,?,?,?,?,?,?)""",
                       (new,ns,raw,jobsha,ch,m["backend"],reg.identity,candidate.qubits,m["shots"],m["batch_size"],e["memory_bytes"],e["work_units"],ts,ts))
                self.runtime._event(db,new,"SUBMITTED",{"request_sha256":jobsha,"circuit_sha256":ch,"backend_identity":reg.identity,"resources":e})
                route="verified-incumbent-no-improvement" if source.hash==candidate.hash else "verified-optimized"
                db.execute("UPDATE optimizer_jobs SET state='DISPATCHED',dispatch_job_id=?,updated_ns=? WHERE id=?",(new,ts,jid))
                self._event(db,jid,"DISPATCHED",{"measurement_job_id":new,"measurement_request_sha256":jobsha,"selected_sha256":ch,
                                             "receipt_sha256":r["receipt_sha"],"checkpoint_sha256":r["checkpoint_sha"],"route":route,
                                             "optimizer_state":receipt["state"],"allow_verified_best":allow_verified_best,"independent_selection_replayed":True,
                                             "source_metrics":metrics(source),"candidate_metrics":metrics(candidate)})
        return {"optimizer":self.status(ns,jid),"measurement":self.runtime.status(ns,new),"idempotent":idempotent}
    def auto_submit(self,ns,circuit,*,backend,shots,seed=0,batch_size=256,max_rounds=4,max_new_passes=64,max_seconds=120,allow_verified_best=False):
        jid=self.submit(ns,circuit,backend=backend,shots=shots,seed=seed,batch_size=batch_size,max_rounds=max_rounds)
        st=self.run(ns,jid,max_new_passes=max_new_passes,max_seconds=max_seconds)
        if st["state"]=="VERIFIED"or (allow_verified_best and st["state"]=="PAUSED"and st["receipt_sha256"]):
            return self.dispatch(ns,jid,allow_verified_best=allow_verified_best)
        return {"optimizer":st,"measurement":None,"idempotent":False}
    def receipt(self,ns,jid):
        with self.runtime.connect()as db:
            r=self._row(db,ns,jid);m=self._request(r);a=self._receipt(r);self._load_circuit(db,ns,r["source_sha"],capture=False)
            if a is not None:self._load_circuit(db,ns,r["best_sha"],capture=False);self._check_checkpoint(r)
            events=db.execute("SELECT * FROM optimizer_events WHERE job_id=? ORDER BY seq",(jid,)).fetchall()
            ev=[{"seq":e["seq"],"time_ns":e["time_ns"],"kind":e["kind"],"payload":_load(e["payload"]),"prev_sha256":e["prev_sha"],"event_sha256":e["event_sha"]}for e in events]
            return {"version":"qos.auto-optimize.receipt.v1","optimizer_job_id":jid,"request":m,"request_sha256":r["request_sha"],"state":r["state"],
                    "source_sha256":r["source_sha"],"best_sha256":r["best_sha"],"selection":a,"selection_sha256":r["receipt_sha"],
                    "checkpoint_sha256":r["checkpoint_sha"],"dispatch_job_id":r["dispatch_job_id"],"events":ev,"event_head_sha256":ev[-1]["event_sha256"]if ev else "0"*64,
                    "scope":"verified optimization before R2 measurement-job admission; no measurement execution or hardware claim in optimizer receipt"}
    def audit(self,ns,jid,*,reverify=False,expected_event_head=None):
        with self.runtime.connect()as db:
            r=self._row(db,ns,jid);m=self._request(r);a=self._receipt(r);source=self._load_circuit(db,ns,r["source_sha"],capture=reverify)
            best=self._load_circuit(db,ns,r["best_sha"],capture=reverify)if a is not None else None
            sealed=self._check_checkpoint(r)if a is not None else None
            events=db.execute("SELECT * FROM optimizer_events WHERE job_id=? ORDER BY seq",(jid,)).fetchall()
            dispatch=self._dispatch_existing(db,r)if r["state"]=="DISPATCHED"else None
        prev="0"*64;state=None;bestsha=None;proofsha=None;checkpoint=None;history=None;count=0;cancel=False;link=None
        for seq,e in enumerate(events):
            p=_load(e["payload"]);record={"job_id":jid,"seq":seq,"time_ns":e["time_ns"],"kind":e["kind"],"payload":p,"prev_sha256":prev}
            if e["seq"]!=seq or e["prev_sha"]!=prev or digest(record)!=e["event_sha"]:raise ValueError("optimizer event chain mismatch")
            kind=e["kind"]
            if kind=="SUBMITTED":
                if seq!=0 or p["request_sha256"]!=r["request_sha"]or p["source_sha256"]!=r["source_sha"]or p["engine_identity"]!=r["engine_identity"]or p["backend_identity"]!=m["backend_identity"]:raise ValueError("optimizer submission event mismatch")
                state="QUEUED"
            elif kind=="ADOPTED":
                f=m["adopted_from"]
                if state!="QUEUED"or f is None or p.get("adopted_from")!=f or p.get("current_engine_identity")!=r["engine_identity"]or p.get("prior_receipt_anchor_preserved")is not True or p.get("current_engine_reverified")is not (f["previous_engine_identity"]==r["engine_identity"])or bestsha is not None:raise ValueError("optimizer adoption transition mismatch")
                bestsha=f["best_sha256"];proofsha=f["receipt_sha256"];checkpoint=f["checkpoint_sha256"];history=f["history_sha256"];count=f["pass_records"];state="PAUSED"
                with self.runtime.connect()as db:
                    old=self._row(db,ns,f["optimizer_job_id"])
                    if old["request_sha"]!=f["request_sha256"]or old["source_sha"]!=r["source_sha"]or old["engine_identity"]!=f["previous_engine_identity"]:raise ValueError("adopted source job mismatch")
                    found=db.execute("SELECT 1 FROM optimizer_events WHERE job_id=? AND event_sha=?",(old["id"],f["event_head_sha256"])).fetchone()
                    if found is None:raise ValueError("adopted event anchor absent")
            elif kind=="CLAIMED":
                if state not in ("QUEUED","PAUSED","BUDGET")or cancel or p["prior_best"]!=bestsha or p["prior_checkpoint_sha256"]!=checkpoint:raise ValueError("optimizer claim transition mismatch")
                state="RUNNING"
            elif kind=="VERIFIED_CHECKPOINT":
                if state!="RUNNING"or cancel or p["state"]not in ("VERIFIED","PAUSED","BUDGET")or p["source_sha256"]!=r["source_sha"]or p["pass_records"]<count:raise ValueError("optimizer checkpoint transition mismatch")
                state=p["state"];bestsha=p["best_sha256"];proofsha=p["receipt_sha256"];checkpoint=p["checkpoint_sha256"];history=p["history_sha256"];count=p["pass_records"]
            elif kind=="CANCEL_REQUESTED":
                if state in TERMINAL or cancel or p["committed_best"]!=bestsha or p["new_state"]!=("RUNNING"if state=="RUNNING"else"CANCELLED"):raise ValueError("optimizer cancellation transition mismatch")
                cancel=True
            elif kind=="CANCELLED":
                if not cancel or p["committed_best"]!=bestsha:raise ValueError("optimizer cancelled transition mismatch")
                state="CANCELLED"
            elif kind=="STALE_REVOKED":
                expected="CANCELLED"if cancel else "PAUSED"if proofsha is not None else "QUEUED"
                if state!="RUNNING"or p["new_state"]!=expected or p["committed_best"]!=bestsha or p["checkpoint_sha256"]!=checkpoint:raise ValueError("optimizer stale lease transition mismatch")
                state=expected
            elif kind=="FAILED":
                if state!="RUNNING"or cancel or p["committed_best"]!=bestsha or p["failure"]!=r["failure"]:raise ValueError("optimizer failure transition mismatch")
                state="FAILED"
            elif kind=="DISPATCHED":
                if cancel or not(state=="VERIFIED"or(state=="PAUSED"and p.get("allow_verified_best")is True))or p["selected_sha256"]!=bestsha or p["receipt_sha256"]!=proofsha or p["checkpoint_sha256"]!=checkpoint or p.get("independent_selection_replayed")is not True or dispatch is None or p["measurement_job_id"]!=dispatch["id"]or p["measurement_request_sha256"]!=dispatch["request_sha"]:raise ValueError("optimizer dispatch transition mismatch")
                state="DISPATCHED";link=p["measurement_job_id"]
            else:raise ValueError("optimizer event kind unknown")
            prev=e["event_sha"]
        if bool(m["adopted_from"] is not None)!=any(e["kind"]=="ADOPTED"for e in events):raise ValueError("adoption event/request mismatch")
        if (state,bestsha,proofsha,checkpoint,history,count,cancel,link)!=(r["state"],r["best_sha"],r["receipt_sha"],r["checkpoint_sha"],r["history_sha"],r["pass_records"],bool(r["cancel_requested"]),r["dispatch_job_id"]):raise ValueError("optimizer state/event mismatch")
        if (state=="RUNNING")!=(r["lease"] is not None and r["expires_ns"] is not None):raise ValueError("optimizer lease/state mismatch")
        if expected_event_head is not None and expected_event_head!=prev:raise ValueError("optimizer external event anchor mismatch")
        if reverify and a is not None:
            if self._identity()!=r["engine_identity"]:raise ValueError("optimizer implementation identity changed")
            self._verify_selection(source,best,a,sealed)
        return {"passed":True,"optimizer_job_id":jid,"state":state,"event_head_sha256":prev,"external_anchor_checked":expected_event_head is not None,
                "pass_records":count,"selection_reverified":bool(reverify and a is not None),"dispatch_job_id":link,
                "scope":"integrity and optional independent optimizer proof replay; does not execute measurement or certify physical hardware"}
