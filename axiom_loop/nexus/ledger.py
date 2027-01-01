"""AXIOM-NEXUS local evidence and compute ledger (SQLite, standard library).

A single SQLite database serializes claims, reservations, checkpoint commits and
event appends. Fence tokens authorize state transitions, not physical worker
execution. Expired reservation is conservatively spent to avoid double allocation.
An external audit anchor is required to detect an administrator rewriting history.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator

MAX_INT = (1 << 63) - 1
ZERO_HASH = "0" * 64
TABLE_KEYS = {
    "budget": ("id",),
    "units": ("unit_id",),
    "evidence": ("evidence_id",),
    "verifications": ("evidence_id", "reviewer"),
    "charges": ("unit_id", "fence", "op_id"),
    "checkpoints": ("checkpoint_id",),
}

class LedgerError(ValueError):
    """Invalid or conflicting ledger operation."""

class Conflict(LedgerError):
    """A claim, identity or compare-and-swap conflict."""

class StaleFence(Conflict):
    """A lease token is no longer authorized."""

class BudgetExceeded(Conflict):
    """The operation exceeds the available integer compute budget."""

def _validate_json(value: Any) -> None:
    if value is None or isinstance(value, (bool, str)):
        return
    if isinstance(value, int):
        return
    if isinstance(value, list):
        for item in value:
            _validate_json(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise LedgerError("canonical object keys must be strings")
            _validate_json(item)
        return
    raise LedgerError("canonical JSON accepts null, bool, int, str, list and dict only")

def canonical_json(value: Any) -> str:
    """Canonical integer-only JSON; no floats, NaN, bytes or implicit key coercion."""
    try:
        _validate_json(value)
        return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (ValueError, TypeError, RecursionError) as exc:
        raise LedgerError("invalid canonical JSON") from exc

def content_id(domain: str, value: Any) -> str:
    _text(domain, "domain")
    return hashlib.sha256((domain + "\x00" + canonical_json(value)).encode("utf-8")).hexdigest()

def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value or len(value) > 1024:
        raise LedgerError(f"invalid {name}")
    return value

def _principal(value: Any, name: str) -> str:
    # Normalize obvious aliases; caller authentication is an external boundary.
    import unicodedata
    return _text(unicodedata.normalize("NFKC",_text(value,name)).strip().casefold(),name)

def _nat(value: Any, name: str, *, positive: bool = False) -> int:
    if type(value) is not int or value < int(positive) or value > MAX_INT:
        raise LedgerError(f"invalid {name}")
    return value

def _hash(value: Any, name: str = "content id") -> str:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise LedgerError(f"invalid {name}")
    return value

SCHEMA = """
CREATE TABLE IF NOT EXISTS budget(
 id INTEGER PRIMARY KEY CHECK(id=1), cap INTEGER NOT NULL CHECK(cap>=0),
 spent INTEGER NOT NULL CHECK(spent>=0 AND spent<=cap));
CREATE TABLE IF NOT EXISTS units(
 unit_id INTEGER PRIMARY KEY CHECK(unit_id>=0), content_id TEXT UNIQUE NOT NULL,
 exclusion_key TEXT NOT NULL, spec TEXT NOT NULL, max_cost INTEGER NOT NULL CHECK(max_cost>0),
 state TEXT NOT NULL CHECK(state IN ('pending','leased','done')),
 fence INTEGER NOT NULL CHECK(fence>=0), worker TEXT, deadline INTEGER,
 reserved INTEGER NOT NULL CHECK(reserved>=0 AND reserved<=max_cost),
 result_evidence TEXT, checkpoint_id TEXT,
 CHECK((state='leased' AND worker IS NOT NULL AND deadline IS NOT NULL)
       OR (state!='leased' AND worker IS NULL AND deadline IS NULL AND reserved=0)));
CREATE UNIQUE INDEX IF NOT EXISTS unique_live_exclusion ON units(exclusion_key) WHERE state='leased';
CREATE UNIQUE INDEX IF NOT EXISTS unique_unit_result ON units(result_evidence) WHERE result_evidence IS NOT NULL;
CREATE TABLE IF NOT EXISTS evidence(
 evidence_id TEXT PRIMARY KEY, producer TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS verifications(
 evidence_id TEXT NOT NULL REFERENCES evidence(evidence_id), reviewer TEXT NOT NULL,
 verdict TEXT NOT NULL CHECK(verdict IN ('pass','fail')), receipt TEXT NOT NULL,
 PRIMARY KEY(evidence_id,reviewer));
CREATE TABLE IF NOT EXISTS charges(
 unit_id INTEGER NOT NULL REFERENCES units(unit_id), fence INTEGER NOT NULL,
 op_id TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>=0),
 PRIMARY KEY(unit_id,fence,op_id));
CREATE TABLE IF NOT EXISTS checkpoints(
 checkpoint_id TEXT PRIMARY KEY, unit_id INTEGER NOT NULL REFERENCES units(unit_id),
 fence INTEGER NOT NULL, parent_id TEXT REFERENCES checkpoints(checkpoint_id),
 payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(
 seq INTEGER PRIMARY KEY, previous TEXT NOT NULL, event_hash TEXT UNIQUE NOT NULL,
 kind TEXT NOT NULL, at_ms INTEGER NOT NULL, body TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
BEGIN SELECT RAISE(ABORT,'append-only event ledger'); END;
CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
BEGIN SELECT RAISE(ABORT,'append-only event ledger'); END;
CREATE TRIGGER IF NOT EXISTS evidence_no_update BEFORE UPDATE ON evidence
BEGIN SELECT RAISE(ABORT,'immutable evidence'); END;
CREATE TRIGGER IF NOT EXISTS evidence_no_delete BEFORE DELETE ON evidence
BEGIN SELECT RAISE(ABORT,'immutable evidence'); END;
CREATE TRIGGER IF NOT EXISTS verification_no_update BEFORE UPDATE ON verifications
BEGIN SELECT RAISE(ABORT,'immutable verification'); END;
CREATE TRIGGER IF NOT EXISTS verification_no_delete BEFORE DELETE ON verifications
BEGIN SELECT RAISE(ABORT,'immutable verification'); END;
CREATE TRIGGER IF NOT EXISTS charges_no_update BEFORE UPDATE ON charges
BEGIN SELECT RAISE(ABORT,'immutable charge'); END;
CREATE TRIGGER IF NOT EXISTS charges_no_delete BEFORE DELETE ON charges
BEGIN SELECT RAISE(ABORT,'immutable charge'); END;
CREATE TRIGGER IF NOT EXISTS checkpoint_no_update BEFORE UPDATE ON checkpoints
BEGIN SELECT RAISE(ABORT,'immutable checkpoint'); END;
CREATE TRIGGER IF NOT EXISTS checkpoint_no_delete BEFORE DELETE ON checkpoints
BEGIN SELECT RAISE(ABORT,'immutable checkpoint'); END;
"""

class Ledger:
    def __init__(self, path: str | Path, budget: int | None = None,
                 *, clock: Callable[[], int] | None = None, timeout: float = 30.0):
        self.path = str(path)
        self.clock = clock or (lambda: time.time_ns() // 1_000_000)
        self.db = sqlite3.connect(self.path, isolation_level=None, timeout=timeout)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute(f"PRAGMA busy_timeout={int(timeout*1000)}")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript(SCHEMA)
        try:
            with self._tx():
                row = self._one("SELECT * FROM budget WHERE id=1")
                if row is None:
                    if budget is None:
                        raise LedgerError("initial budget required")
                    cap = _nat(budget, "budget")
                    self.db.execute("INSERT INTO budget VALUES(1,?,0)", (cap,))
                    self._event("initialize", {"cap": cap}, [self._snapshot("budget", 1)])
                elif budget is not None and _nat(budget, "budget") != row["cap"]:
                    raise Conflict("budget differs from existing ledger")
        except BaseException:
            self.db.close()
            raise

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> Ledger:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    @contextmanager
    def _tx(self) -> Iterator[None]:
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def _one(self, sql: str, args: tuple = ()) -> dict | None:
        row = self.db.execute(sql, args).fetchone()
        return dict(row) if row is not None else None

    def _snapshot(self, table: str, *key: Any) -> dict:
        cols = TABLE_KEYS[table]
        row = self._one(f"SELECT * FROM {table} WHERE " + " AND ".join(c+"=?" for c in cols), tuple(key))
        if row is None:
            raise LedgerError("missing projection row")
        return {"table": table, "row": row}

    def _now(self) -> int:
        value = _nat(self.clock(), "clock")
        tip = self._one("SELECT at_ms FROM events ORDER BY seq DESC LIMIT 1")
        return max(value, tip["at_ms"] if tip else 0)

    def _event(self, kind: str, payload: dict, changes: list[dict], *, now: int | None = None) -> str:
        # Caller holds BEGIN IMMEDIATE; therefore seq+tip update is atomic.
        last = self._one("SELECT seq,event_hash,at_ms FROM events ORDER BY seq DESC LIMIT 1")
        seq = 1 if last is None else last["seq"]+1
        previous = ZERO_HASH if last is None else last["event_hash"]
        at = self._now() if now is None else now
        if last and at < last["at_ms"]:
            raise LedgerError("event time moved backwards")
        body = {"payload": payload, "changes": changes}
        value = {"seq": seq, "previous": previous, "kind": kind, "at_ms": at, "body": body}
        event_hash = content_id("axiom-nexus/event/v1", value)
        self.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",
                        (seq, previous, event_hash, kind, at, canonical_json(body)))
        return event_hash

    def tip(self) -> str:
        row = self._one("SELECT event_hash FROM events ORDER BY seq DESC LIMIT 1")
        return row["event_hash"] if row else ZERO_HASH

    def totals(self) -> dict:
        row = self._one("""SELECT cap,spent,COALESCE((SELECT SUM(reserved) FROM units
                           WHERE state='leased'),0) AS reserved FROM budget WHERE id=1""")
        assert row is not None
        row["available"] = row["cap"]-row["spent"]-row["reserved"]
        return row

    def get_unit(self, unit_id: int) -> dict:
        _nat(unit_id,"unit id")
        row = self._one("SELECT * FROM units WHERE unit_id=?", (unit_id,))
        if row is None:
            raise LedgerError("unknown unit")
        return row

    def register_unit(self, unit_id: int, spec: dict, max_cost: int, *, exclusion_key: str | None = None) -> str:
        uid = _nat(unit_id,"unit id"); cost = _nat(max_cost,"max cost",positive=True)
        if not isinstance(spec,dict):
            raise LedgerError("spec must be a mapping")
        # Same specification is deduplicated across unit IDs, regardless of caller's exclusion tag.
        cid = content_id("axiom-nexus/unit/v1", spec)
        group = _text(exclusion_key if exclusion_key is not None else cid,"exclusion key")
        enc = canonical_json(spec)
        with self._tx():
            old = self._one("SELECT * FROM units WHERE unit_id=? OR content_id=?", (uid,cid))
            if old:
                if old["unit_id"] == uid and old["content_id"] == cid and old["spec"] == enc and old["max_cost"] == cost and old["exclusion_key"] == group:
                    return cid
                raise Conflict("unit identity, content or allocation collision")
            self.db.execute("INSERT INTO units VALUES(?,?,?,?,?,'pending',0,NULL,NULL,0,NULL,NULL)",
                            (uid,cid,group,enc,cost))
            self._event("unit_registered",{"unit_id":uid,"content_id":cid},[self._snapshot("units",uid)])
        return cid

    def _expire(self, now: int) -> list[int]:
        expired = [dict(r) for r in self.db.execute("SELECT * FROM units WHERE state='leased' AND deadline<=? ORDER BY unit_id",(now,))]
        for row in expired:
            uid = row["unit_id"]; outstanding = row["reserved"]
            # A stale process might still run outside the DB. Do not silently refund its reservation.
            self.db.execute("UPDATE budget SET spent=spent+? WHERE id=1",(outstanding,))
            self.db.execute("UPDATE units SET state='pending',worker=NULL,deadline=NULL,reserved=0 WHERE unit_id=?",(uid,))
            self._event("lease_expired",{"unit_id":uid,"fence":row["fence"],"forfeit":outstanding},
                        [self._snapshot("units",uid),self._snapshot("budget",1)],now=now)
        return [r["unit_id"] for r in expired]

    def recover(self) -> list[int]:
        with self._tx():
            return self._expire(self._now())

    def claim(self, unit_id: int, worker: str, lease_ms: int) -> dict:
        uid=_nat(unit_id,"unit id"); who=_principal(worker,"worker"); duration=_nat(lease_ms,"lease",positive=True)
        # Recovery is committed independently, even if a subsequent claim is refused.
        self.recover()
        with self._tx():
            now=self._now()
            row=self.get_unit(uid)
            if row["state"]!="pending":
                raise Conflict("unit not claimable")
            existing=self._one("SELECT unit_id FROM units WHERE exclusion_key=? AND state='leased'",(row["exclusion_key"],))
            if existing is not None:
                raise Conflict("mutually exclusive group already leased")
            if self.totals()["available"] < row["max_cost"]:
                raise BudgetExceeded("insufficient compute reservation")
            fence=row["fence"]+1
            _nat(fence,"fence",positive=True)
            deadline=_nat(now+duration,"deadline",positive=True)
            self.db.execute("UPDATE units SET state='leased',fence=?,worker=?,deadline=?,reserved=max_cost WHERE unit_id=?",
                            (fence,who,deadline,uid))
            self._event("claim",{"unit_id":uid,"worker":who,"fence":fence,"deadline":deadline},
                        [self._snapshot("units",uid)],now=now)
            return {"unit_id":uid,"worker":who,"fence":fence,"deadline":deadline,"reserved":row["max_cost"],"checkpoint_id":row["checkpoint_id"]}

    def _authorized(self, uid: int, worker: str, fence: int, now: int) -> dict:
        _nat(uid,"unit id");worker=_principal(worker,"worker");_nat(fence,"fence",positive=True)
        row=self.get_unit(uid)
        if row["state"]!="leased" or row["worker"]!=worker or row["fence"]!=fence or row["deadline"]<=now:
            raise StaleFence("lease expired, released or superseded")
        return row

    def renew(self, unit_id:int, worker:str, fence:int, lease_ms:int) -> int:
        duration=_nat(lease_ms,"lease",positive=True)
        with self._tx():
            now=self._now(); row=self._authorized(unit_id,worker,fence,now)
            deadline=_nat(now+duration,"deadline",positive=True)
            if deadline<=row["deadline"]:
                raise Conflict("renewal must extend deadline")
            self.db.execute("UPDATE units SET deadline=? WHERE unit_id=?",(deadline,unit_id))
            self._event("renew",{"unit_id":unit_id,"fence":fence,"deadline":deadline},[self._snapshot("units",unit_id)],now=now)
            return deadline

    def charge(self, unit_id:int, worker:str, fence:int, op_id:str, amount:int) -> bool:
        op=_text(op_id,"operation id"); cost=_nat(amount,"amount")
        with self._tx():
            now=self._now(); row=self._authorized(unit_id,worker,fence,now)
            old=self._one("SELECT * FROM charges WHERE unit_id=? AND fence=? AND op_id=?",(unit_id,fence,op))
            if old:
                if old["amount"]==cost: return False
                raise Conflict("operation id replay with different cost")
            if cost>row["reserved"]:
                raise BudgetExceeded("claim reservation exceeded")
            self.db.execute("INSERT INTO charges VALUES(?,?,?,?)",(unit_id,fence,op,cost))
            self.db.execute("UPDATE units SET reserved=reserved-? WHERE unit_id=?",(cost,unit_id))
            self.db.execute("UPDATE budget SET spent=spent+? WHERE id=1",(cost,))
            self._event("charge",{"unit_id":unit_id,"fence":fence,"op_id":op,"amount":cost},
                        [self._snapshot("charges",unit_id,fence,op),self._snapshot("units",unit_id),self._snapshot("budget",1)],now=now)
            return True

    def checkpoint(self, unit_id:int, worker:str, fence:int, payload:dict, *, parent_id:str|None=None) -> str:
        if not isinstance(payload,dict):raise LedgerError("checkpoint payload must be mapping")
        if parent_id is not None:_hash(parent_id,"parent checkpoint")
        body=canonical_json(payload)
        with self._tx():
            now=self._now();row=self._authorized(unit_id,worker,fence,now)
            cid=content_id("axiom-nexus/checkpoint/v1",{"unit_id":unit_id,"fence":fence,"parent_id":parent_id,"payload":payload})
            old=self._one("SELECT * FROM checkpoints WHERE checkpoint_id=?",(cid,))
            if old:
                if old["unit_id"]==unit_id and old["fence"]==fence and old["parent_id"]==parent_id and old["payload"]==body and row["checkpoint_id"]==cid:
                    return cid
                raise Conflict("checkpoint replay or collision")
            if row["checkpoint_id"]!=parent_id:
                raise Conflict("checkpoint parent changed")
            self.db.execute("INSERT INTO checkpoints VALUES(?,?,?,?,?)",(cid,unit_id,fence,parent_id,body))
            self.db.execute("UPDATE units SET checkpoint_id=? WHERE unit_id=?",(cid,unit_id))
            self._event("checkpoint",{"unit_id":unit_id,"fence":fence,"checkpoint_id":cid},
                        [self._snapshot("checkpoints",cid),self._snapshot("units",unit_id)],now=now)
            return cid

    def resume(self, unit_id:int, worker:str, fence:int) -> dict|None:
        with self._tx():
            row=self._authorized(unit_id,worker,fence,self._now())
            if row["checkpoint_id"] is None:return None
            cp=self._one("SELECT * FROM checkpoints WHERE checkpoint_id=?",(row["checkpoint_id"],))
            assert cp is not None
            cp["payload"]=json.loads(cp["payload"])
            return cp

    def _evidence_envelope(self, producer:str, payload:dict, sources:list[str]|None, claim:dict|None=None) -> dict:
        who=_principal(producer,"producer")
        if not isinstance(payload,dict):raise LedgerError("evidence payload must be mapping")
        if sources is not None and not isinstance(sources,list):raise LedgerError("sources must be list")
        src=sorted(set(_hash(x,"source id") for x in (sources or [])))
        envelope={"producer":who,"payload":payload,"sources":src}
        if claim is not None:envelope["claim"]=claim
        return envelope

    def _insert_evidence(self,envelope:dict,expected_id:str|None=None) -> str:
        # Must hold transaction. Referenced content IDs are custody only, not verified claims.
        who=envelope["producer"];enc=canonical_json(envelope);eid=content_id("axiom-nexus/evidence/v1",envelope)
        if expected_id is not None and _hash(expected_id)!=eid:raise Conflict("evidence content id mismatch")
        old=self._one("SELECT * FROM evidence WHERE evidence_id=?",(eid,))
        if old:
            if old["producer"]==who and old["body"]==enc:return eid
            raise Conflict("evidence hash collision")
        for source in envelope["sources"]:
            if self._one("SELECT evidence_id FROM evidence WHERE evidence_id=?",(source,)) is None:
                raise LedgerError("unknown source evidence")
        self.db.execute("INSERT INTO evidence VALUES(?,?,?)",(eid,who,enc))
        self._event("evidence",{"evidence_id":eid,"producer":who},[self._snapshot("evidence",eid)])
        return eid

    def evidence(self, producer:str, payload:dict, *, sources:list[str]|None=None, expected_id:str|None=None) -> str:
        envelope=self._evidence_envelope(producer,payload,sources)
        with self._tx():
            return self._insert_evidence(envelope,expected_id)

    def record_result(self,unit_id:int,worker:str,fence:int,payload:dict,*,sources:list[str]|None=None) -> str:
        with self._tx():
            row=self._authorized(unit_id,worker,fence,self._now())
            env=self._evidence_envelope(worker,payload,sources,{"unit_id":unit_id,"fence":fence,"unit_content_id":row["content_id"]})
            return self._insert_evidence(env)

    def verify_evidence(self, evidence_id:str, reviewer:str, verdict:str, receipt:dict) -> bool:
        eid=_hash(evidence_id);who=_principal(reviewer,"reviewer")
        if verdict not in ("pass","fail"):raise LedgerError("invalid verdict")
        if not isinstance(receipt,dict) or not receipt:raise LedgerError("nonempty independent receipt required")
        enc=canonical_json(receipt)
        with self._tx():
            row=self._one("SELECT * FROM evidence WHERE evidence_id=?",(eid,))
            if row is None:raise LedgerError("unknown evidence")
            if row["producer"]==who:raise Conflict("verifier self-approval forbidden")
            old=self._one("SELECT * FROM verifications WHERE evidence_id=? AND reviewer=?",(eid,who))
            if old:
                if old["verdict"]==verdict and old["receipt"]==enc:return False
                raise Conflict("verification replay differs")
            self.db.execute("INSERT INTO verifications VALUES(?,?,?,?)",(eid,who,verdict,enc))
            self._event("verify",{"evidence_id":eid,"reviewer":who,"verdict":verdict},[self._snapshot("verifications",eid,who)])
            return True

    def accepted(self,evidence_id:str) -> bool:
        eid=_hash(evidence_id)
        verdicts=[r[0]for r in self.db.execute("SELECT verdict FROM verifications WHERE evidence_id=?",(eid,))]
        return "pass" in verdicts and "fail" not in verdicts

    def _complete(self,unit_id:int,worker:str,fence:int,eid:str,now:int,row:dict) -> None:
        ev=self._one("SELECT * FROM evidence WHERE evidence_id=?",(eid,))
        if ev is None or ev["producer"]!=_principal(worker,"worker"):raise Conflict("result must be registered by claim owner")
        enc=json.loads(ev["body"])
        expected={"unit_id":unit_id,"fence":fence,"unit_content_id":row["content_id"]}
        if enc.get("claim")!=expected:raise Conflict("result evidence not bound to current claim")
        self.db.execute("UPDATE units SET state='done',worker=NULL,deadline=NULL,reserved=0,result_evidence=? WHERE unit_id=?",(eid,unit_id))
        self._event("complete",{"unit_id":unit_id,"fence":fence,"evidence_id":eid,"released":row["reserved"]},
                    [self._snapshot("units",unit_id)],now=now)

    def complete(self, unit_id:int, worker:str, fence:int, evidence_id:str) -> None:
        eid=_hash(evidence_id)
        with self._tx():
            now=self._now();row=self._authorized(unit_id,worker,fence,now)
            self._complete(unit_id,worker,fence,eid,now,row)

    def finish(self,unit_id:int,worker:str,fence:int,payload:dict,*,sources:list[str]|None=None) -> str:
        """Atomic claim-bound evidence creation and completion. Not verifier approval."""
        with self._tx():
            now=self._now();row=self._authorized(unit_id,worker,fence,now)
            envelope=self._evidence_envelope(worker,payload,sources,{"unit_id":unit_id,"fence":fence,"unit_content_id":row["content_id"]})
            eid=self._insert_evidence(envelope)
            # If wall clock advanced during evidence append, recheck expiration before commit.
            now=self._now();row=self._authorized(unit_id,worker,fence,now)
            self._complete(unit_id,worker,fence,eid,now,row)
            return eid

    def release(self, unit_id:int, worker:str, fence:int) -> None:
        with self._tx():
            now=self._now();row=self._authorized(unit_id,worker,fence,now)
            self.db.execute("UPDATE units SET state='pending',worker=NULL,deadline=NULL,reserved=0 WHERE unit_id=?",(unit_id,))
            self._event("release",{"unit_id":unit_id,"fence":fence,"released":row["reserved"]},
                        [self._snapshot("units",unit_id)],now=now)

    def audit(self, *, anchor:str|None=None) -> dict:
        """Check exact chain, canonical event syntax, and all materialized projections.
        Anchor, if supplied, is expected *tip*, obtained independently before audit.
        Does not authenticate DB owner or prove scientific validity of evidence.
        """
        if anchor is not None:_hash(anchor,"audit anchor")
        self.db.execute("BEGIN")
        try:
            prev=ZERO_HASH; seq=0; last_time=0
            projected={table:{} for table in TABLE_KEYS}
            for raw in self.db.execute("SELECT * FROM events ORDER BY seq"):
                row=dict(raw);seq+=1
                body=json.loads(row["body"])
                if row["seq"]!=seq or row["previous"]!=prev or row["at_ms"]<last_time or canonical_json(body)!=row["body"]:
                    raise LedgerError("event ordering or canonical chain mismatch")
                expected=content_id("axiom-nexus/event/v1",{"seq":seq,"previous":prev,"kind":row["kind"],"at_ms":row["at_ms"],"body":body})
                if expected!=row["event_hash"]:raise LedgerError("event hash mismatch")
                for change in body["changes"]:
                    table=change["table"];value=change["row"];key=tuple(value[k]for k in TABLE_KEYS[table])
                    projected[table][key]=value
                prev=expected;last_time=row["at_ms"]
            if seq==0:raise LedgerError("missing initial ledger event")
            if anchor is not None and prev!=anchor:raise Conflict("external tip mismatch")
            for table,rows in projected.items():
                actual={tuple(r[k]for k in TABLE_KEYS[table]):dict(r)for r in self.db.execute(f"SELECT * FROM {table}")}
                if rows!=actual:raise LedgerError(f"projection differs: {table}")
            if self.totals()["available"]<0:raise LedgerError("budget overbooked")
            return {"ok":True,"events":seq,"tip":prev,"totals":self.totals()}
        finally:
            self.db.execute("ROLLBACK")

# Distinct, executable R1 work units. No repository reads are required for these
# self-contained ledger properties; repos retained in the common runner ABI.
def _must_raise(kind: type[BaseException], fn: Callable, *a: Any, **kw: Any) -> str:
    try:
        fn(*a,**kw)
    except kind as exc:
        return type(exc).__name__
    raise AssertionError(f"expected {kind.__name__}")

def _case_unit(ledger:Ledger,uid:int,cost:int=3,group:str|None=None) -> str:
    return ledger.register_unit(uid,{"test_unit":uid,"objective":"isolated ledger acceptance"},cost,exclusion_key=group)

def _workers(path:str,requests:list[tuple[int,str]],mode:str="claim") -> list[dict]:
    import subprocess,sys
    # Spawn independent processes before releasing a common barrier file.
    barrier=path+".barrier"
    tasks=[subprocess.Popen([sys.executable,str(Path(__file__).resolve()),"_worker",path,mode,str(uid),who,barrier],
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)for uid,who in requests]
    Path(barrier).touch()
    out=[]
    try:
        for proc in tasks:
            stdout,stderr=proc.communicate(timeout=30)
            assert proc.returncode==0,(proc.returncode,stderr)
            out.append(json.loads(stdout))
    finally:
        for proc in tasks:
            if proc.poll() is None:proc.kill();proc.wait()
    return out

def _case(unit_id:int,path:str) -> tuple[dict,dict,str]:
    class Clock:
        value=1000
        def __call__(self):return self.value
    c=Clock()
    if unit_id in (19,21,31):
        # Real wall-clock leases for contention across independent processes.
        cap=5 if unit_id==21 else 100
        with Ledger(path,cap)as l:
            if unit_id==19:
                _case_unit(l,1)
                req=[(1,f"worker-{i}")for i in range(8)]
            elif unit_id==21:
                for i in range(8):_case_unit(l,i,3)
                req=[(i,f"worker-{i}")for i in range(8)]
            else:req=[(i,f"writer-{i}")for i in range(8)]
        r=_workers(path,req,"evidence"if unit_id==31 else "claim")
        with Ledger(path)as l:
            a=l.audit()
            wins=sum(x["ok"]for x in r)
            if unit_id==31:
                ids=[x["evidence_id"]for x in r];assert wins==8 and len(set(ids))==8 and a["events"]==9
                return {"workers":8,"writes":wins,"unique_ids":len(set(ids)),"events":a["events"]},{"writes":8,"unique_ids":8,"events":9},"Independent subprocess evidence contention and unique canonical append"
            assert wins==1 and a["totals"]["reserved"]==3
            if unit_id==21:assert a["totals"]["available"]==2
            return {"workers":8,"winners":wins,"refused":8-wins,"reserved":a["totals"]["reserved"],"available":a["totals"]["available"],"audit":True},{"winners":1,"refused":7,"reserved":3},"Real independent subprocess contention for same unit" if unit_id==19 else "Real independent subprocess budget contention across different units"
    with Ledger(path,100,clock=c)as l:
        if unit_id==17:
            e=l.evidence("producer",{"b":2,"a":1});tip=l.tip()
            assert l.evidence("producer",{"a":1,"b":2})==e and l.tip()==tip
            _must_raise(Conflict,l.evidence,"producer",{"a":2},expected_id=e)
            _must_raise(LedgerError,l.evidence,"producer",{"bad":1.1})
            _must_raise(LedgerError,l.evidence,"producer",{"x":1},sources=["f"*64])
            _case_unit(l,1);_must_raise(Conflict,l.register_unit,2,{"test_unit":1,"objective":"isolated ledger acceptance"},3)
            assert l.audit()["ok"]
            return {"dedupe":True,"hash_mismatch_rejected":True,"float_rejected":True,"unregistered_source_rejected":True,"duplicate_work_rejected":True},{"all":True},"Canonical IDs, collisions and untrusted source refusal"
        if unit_id==18:
            l.evidence("producer",{"x":1});anchor=l.tip()
            _must_raise(sqlite3.IntegrityError,l.db.execute,"UPDATE events SET body='{}' WHERE seq=1")
            _must_raise(sqlite3.IntegrityError,l.db.execute,"DELETE FROM events WHERE seq=1")
            assert l.audit(anchor=anchor)["ok"]
            _must_raise(Conflict,l.audit,anchor="f"*64)
            l.db.execute("DROP TRIGGER events_no_update");l.db.execute("UPDATE events SET body='{}' WHERE seq=2")
            _must_raise(LedgerError,l.audit)
            return {"update_refused":True,"delete_refused":True,"anchor_matched":True,"wrong_anchor_refused":True,"tampering_detected":True},{"all":True},"Append-only triggers and independent chain/tip audit"
        if unit_id==20:
            _case_unit(l,1,group="a");_case_unit(l,2,group="a");_case_unit(l,3,group="b")
            f=l.claim(1,"a",100);_must_raise(Conflict,l.claim,2,"b",100)
            l.claim(3,"c",100);l.release(1,"a",f["fence"]);l.claim(2,"b",100)
            assert l.totals()["reserved"]==6 and l.audit()["ok"]
            return {"overlap_refused":True,"disjoint_claimed":True,"released_group_reused":True,"reserved":6},{"all":True,"reserved":6},"Exclusive group fencing, distinct group concurrency"
        if unit_id==22:
            _case_unit(l,1,5);f=l.claim(1,"w",100)["fence"]
            assert l.charge(1,"w",f,"op",2);tip=l.tip();assert not l.charge(1,"w",f,"op",2)and l.tip()==tip
            _must_raise(Conflict,l.charge,1,"w",f,"op",3)
            _must_raise(BudgetExceeded,l.charge,1,"w",f,"over",4)
            assert l.totals()=={"cap":100,"spent":2,"reserved":3,"available":95}
            return {"idempotent":True,"conflict_refused":True,"overcharge_refused":True,"totals":l.audit()["totals"]},{"spent":2,"reserved":3,"available":95},"Exact integer reservation and idempotent usage charge"
        if unit_id==23:
            _case_unit(l,1,8);f=l.claim(1,"old",10)["fence"];l.charge(1,"old",f,"part",3);c.value=1010
            _must_raise(StaleFence,l.charge,1,"old",f,"late",1)
            assert l.recover()==[1];assert l.totals()["spent"]==8 and l.totals()["reserved"]==0
            g=l.claim(1,"new",10)["fence"];assert g==f+1
            _must_raise(StaleFence,l.release,1,"old",f)
            return {"old_fence":f,"new_fence":g,"forfeit":5,"totals":l.audit()["totals"]},{"new_fence":2,"spent":8,"reserved":8},"Expired reservation conservatively spent; stale fence denied"
        if unit_id==24:
            _case_unit(l,1);f=l.claim(1,"w",10)["fence"];c.value=1005;assert l.renew(1,"w",f,20)==1025
            _must_raise(Conflict,l.renew,1,"w",f,5)
            c.value=1011;assert l.recover()==[]
            c.value=1025;_must_raise(StaleFence,l.renew,1,"w",f,20);assert l.recover()==[1]
            return {"extended_deadline":1025,"old_deadline_not_expired":True,"expired_refused":True,"audit":l.audit()["ok"]},{"extended_deadline":1025,"all":True},"Lease renewal, exact deadline and stale renewal refusal"
        if unit_id==25:
            _case_unit(l,1,5);f=l.claim(1,"crashed",10)["fence"];cp=l.checkpoint(1,"crashed",f,{"progress":4});c.value=1011;l.recover()
            g=l.claim(1,"resume",20)["fence"];r=l.resume(1,"resume",g)
            assert r["checkpoint_id"]==cp and r["payload"]=={"progress":4} and r["fence"]==f
            _must_raise(StaleFence,l.checkpoint,1,"crashed",f,{"progress":99},parent_id=cp)
            new=l.checkpoint(1,"resume",g,{"progress":8},parent_id=cp);assert l.resume(1,"resume",g)["checkpoint_id"]==new
            return {"old_checkpoint":cp,"new_checkpoint":new,"resumed_progress":4,"stale_refused":True,"audit":l.audit()["ok"]},{"resumed_progress":4,"stale_refused":True},"Crash/lease restart checkpoint lineage"
        if unit_id==26:
            _case_unit(l,1);f=l.claim(1,"w",100)["fence"];a=l.checkpoint(1,"w",f,{"stage":1});tip=l.tip()
            assert l.checkpoint(1,"w",f,{"stage":1})==a and l.tip()==tip
            _must_raise(Conflict,l.checkpoint,1,"w",f,{"stage":2})
            b=l.checkpoint(1,"w",f,{"stage":2},parent_id=a)
            _must_raise(Conflict,l.checkpoint,1,"w",f,{"stage":1})
            assert l.resume(1,"w",f)["checkpoint_id"]==b
            return {"idempotent":True,"parent_CAS":True,"old_replay_refused":True,"audit":l.audit()["ok"]},{"all":True},"Checkpoint CAS and stale replay negative controls"
        if unit_id==27:
            e=l.evidence("author",{"data":"test"});assert not l.accepted(e)
            _must_raise(Conflict,l.verify_evidence,e,"author","pass",{"test":True})
            _must_raise(Conflict,l.verify_evidence,e," AUTHOR ","pass",{"test":True})
            assert l.verify_evidence(e,"reviewer","pass",{"independent":True})and l.accepted(e)
            derived=l.evidence("another-author",{"derived":True},sources=[e])
            assert not l.accepted(derived)  # Accepted source does not confer acceptance.

            tip=l.tip();assert not l.verify_evidence(e,"reviewer","pass",{"independent":True}) and l.tip()==tip
            _must_raise(Conflict,l.verify_evidence,e,"reviewer","fail",{"independent":True})
            l.verify_evidence(e,"second-reviewer","fail",{"negative":True});assert not l.accepted(e)
            return {"self_approval_refused":True,"obvious_identity_alias_refused":True,"external_pass_accepted":True,"no_inherited_source_approval":True,"conflict_replay_refused":True,"independent_fail_not_accepted":True,"audit":l.audit()["ok"]},{"all":True},"Independent verifier identity separation and fail-closed reviewer disagreement"
        if unit_id==28:
            _case_unit(l,1,5);_case_unit(l,2,5);f=l.claim(1,"w",100)["fence"];g=l.claim(2,"w",100)["fence"]
            unrelated=l.evidence("w",{"old":True});_must_raise(Conflict,l.complete,1,"w",f,unrelated)
            _must_raise(Conflict,l.complete,1,"w",f,"f"*64)
            result=l.record_result(1,"w",f,{"claim":1});_must_raise(Conflict,l.complete,2,"w",g,result)
            l.charge(1,"w",f,"part",2);l.complete(1,"w",f,result);assert not l.accepted(result)
            _must_raise(Conflict,l.claim,1,"other",100);_must_raise(StaleFence,l.complete,1,"w",f,result)
            e=l.finish(2,"w",g,{"atomic":True});assert l.get_unit(2)["result_evidence"]==e
            return {"unbound_refused":True,"unknown_refused":True,"cross_unit_replay_refused":True,"done_reclaim_refused":True,"atomic_finish":True,"totals":l.audit()["totals"]},{"all":True,"spent":2,"reserved":0},"Claim-bound output, atomic result finish, no implicit acceptance"
        if unit_id==29:
            _case_unit(l,1);f=l.claim(1,"w",100)["fence"];before=l.audit()
            _must_raise(LedgerError,l.finish,1,"w",f,{"x":1},sources=["f"*64])
            _must_raise(BudgetExceeded,l.charge,1,"w",f,"over",9)
            _must_raise(Conflict,l.checkpoint,1,"w",f,{"x":2},parent_id="f"*64)
            assert l.audit()==before and l.get_unit(1)["state"]=="leased"
            return {"rollback_exact":True,"events":before["events"],"tip":before["tip"]},{"rollback_exact":True},"Refused transaction leaves no evidence, state or budget mutation"
        if unit_id==30:
            _case_unit(l,1);l.claim(1,"w",100);tip=l.tip();l.db.execute("UPDATE units SET reserved=1 WHERE unit_id=1")
            assert l.tip()==tip;_must_raise(LedgerError,l.audit,anchor=tip)
            return {"chain_tip_unchanged":True,"projection_tamper_detected":True},{"all":True},"Materialized state tamper detection beyond hash chain"
        if unit_id==32:
            import subprocess,sys
            _case_unit(l,1,5);f=l.claim(1,"w",10)["fence"];l.checkpoint(1,"w",f,{"durable":True});anchor=l.tip();before=l.audit()
            # An actual subprocess dies with an uncommitted write; SQLite WAL rolls it back.
            code="import sqlite3,os,sys;c=sqlite3.connect(sys.argv[1]);c.execute('BEGIN IMMEDIATE');c.execute('UPDATE budget SET spent=99 WHERE id=1');os._exit(7)"
            p=subprocess.run([sys.executable,"-c",code,path],timeout=30);assert p.returncode==7
            with Ledger(path,clock=c)as reopened:
                assert reopened.audit(anchor=anchor)==before
                c.value=1010;assert reopened.recover()==[1];assert reopened.totals()["spent"]==5
            return {"process_exit":7,"rollback_on_death":True,"anchor_durable":True,"lease_recovery":True},{"all":True},"Durability across process death and reopen"
    raise AssertionError("unimplemented work unit")

def run_case(unit_id:int,repos:dict) -> dict:
    import tempfile
    if type(unit_id)is not int or not 17<=unit_id<=32:
        raise LedgerError("ledger work units are 17..32")
    with tempfile.TemporaryDirectory(prefix=f"nexus-ledger-{unit_id}-")as d:
        try:
            observed,expected,scope=_case(unit_id,str(Path(d)/"ledger.sqlite"))
            return {"unit_id":unit_id,"passed":True,"observed":observed,"expected":expected,"scope":scope,
                    "sources":["axiom_loop/nexus/ledger.py","Python stdlib sqlite3; isolated run-local database"]}
        except Exception as exc:
            return {"unit_id":unit_id,"passed":False,"observed":{"error":type(exc).__name__,"detail":str(exc)},
                    "expected":{"all_assertions_pass":True},"scope":"ledger acceptance case failed","sources":["axiom_loop/nexus/ledger.py"]}

def _worker(path:str,mode:str,uid:int,worker:str,barrier:str) -> dict:
    until=time.monotonic()+15
    while not Path(barrier).exists():
        if time.monotonic()>until:raise RuntimeError("barrier timeout")
        time.sleep(0.002)
    with Ledger(path)as l:
        try:
            if mode=="evidence":return {"ok":True,"evidence_id":l.evidence(worker,{"worker_id":uid})}
            return {"ok":True,"claim":l.claim(uid,worker,60_000)}
        except Conflict as exc:return {"ok":False,"error":type(exc).__name__}

if __name__=="__main__":
    import sys
    if len(sys.argv)>1 and sys.argv[1]=="_worker":
        print(json.dumps(_worker(sys.argv[2],sys.argv[3],int(sys.argv[4]),sys.argv[5],sys.argv[6])))
    else:
        results=[run_case(i,{})for i in range(17,33)]
        print(json.dumps(results,indent=2))
        sys.exit(0 if all(r["passed"]for r in results)else 1)
