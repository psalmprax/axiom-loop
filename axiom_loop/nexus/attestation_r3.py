"""Externally anchored threshold custody, signed epochs and transactional replay fencing.

Caller supplies the root registry and expected checkpoint. The local demo uses
test principals, not real institutional identities. Independent scientific
verification is still required; none of these signatures proves a theorem.
"""
from __future__ import annotations
import sqlite3
from pathlib import Path
from copy import deepcopy
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from .contract import canonical_bytes, content_id, parse_json
from .attestation import HEX64,HEX128,pubhex,key_id,validate_policy,verify_graph
TAG=b"AXIOM-NEXUS/root-custody/v1\0"
ZERO="0"*64

def _hex(v,p=HEX64):
    if type(v) is not str or p.fullmatch(v) is None: raise ValueError("invalid digest")
    return v

def validate_anchor(a):
    if type(a) is not dict or set(a)!={"schema","purpose","threshold","roots"} or a["schema"]!="axiom-nexus-root-anchor/1":
        raise ValueError("root anchor schema")
    roots=a["roots"]; threshold=a["threshold"]
    if type(a["purpose"]) is not str or not a["purpose"] or type(roots) is not list or type(threshold) is not int or not 2<=threshold<=len(roots)<=32:
        raise ValueError("invalid quorum")
    ids=set();names=set();domains=set()
    for r in roots:
        if type(r) is not dict or set(r)!={"key_id","public_key","principal","domain"}: raise ValueError("root record")
        if key_id(r["public_key"])!=r["key_id"] or r["key_id"] in ids: raise ValueError("duplicate or mismatched root key")
        for field,used in (("principal",names),("domain",domains)):
            val=r[field]
            if type(val) is not str or not val or val.strip().casefold()!=val or val in used: raise ValueError("root independence")
            used.add(val)
        ids.add(r["key_id"])
    canonical_bytes(a)
    return a

def checkpoint_body(anchor,epoch,previous,policy,run,graph,revoked):
    validate_anchor(anchor);validate_policy(policy);_hex(previous);_hex(run)
    if type(epoch) is not int or epoch<1: raise ValueError("invalid epoch")
    if type(revoked) is not list or revoked!=sorted(set(revoked)): raise ValueError("noncanonical revocation set")
    for x in revoked: _hex(x)
    policy_ids={r["key_id"] for r in policy["keys"]}
    if policy_ids.intersection(revoked) or policy_ids.intersection({r["key_id"]for r in anchor["roots"]}): raise ValueError("revoked or root key in role policy")
    audit=verify_graph(graph,policy,run)
    return {"schema":"axiom-nexus-root-checkpoint/1","anchor_id":content_id(anchor),"epoch":epoch,"previous":previous,
            "policy_id":content_id(policy),"run_id":run,"graph_id":content_id(graph),"revoked":revoked,
            "receipts":audit["admitted_receipts"]}

def root_signature(private,body):
    return {"key_id":key_id(pubhex(private)),"signature":private.sign(TAG+canonical_bytes(body)).hex()}

def build_checkpoint(anchor,epoch,previous,policy,run,graph,revoked,signers):
    body=checkpoint_body(anchor,epoch,previous,policy,run,graph,revoked)
    return {"body":body,"signatures":sorted([root_signature(k,body)for k in signers],key=lambda v:v["key_id"]),
            "policy":policy,"graph":graph}

def verify_checkpoint(anchor,checkpoint):
    if type(checkpoint) is not dict or set(checkpoint)!={"body","signatures","policy","graph"}: raise ValueError("checkpoint schema")
    b=checkpoint["body"]
    expected=checkpoint_body(anchor,b["epoch"],b["previous"],checkpoint["policy"],b["run_id"],checkpoint["graph"],b["revoked"])
    if b!=expected: raise ValueError("checkpoint commitment mismatch")
    roots={r["key_id"]:r for r in anchor["roots"]}
    signatures=checkpoint["signatures"]
    if type(signatures) is not list or not anchor["threshold"]<=len(signatures)<=len(roots): raise ValueError("root quorum missing")
    ids=[]
    for sig in signatures:
        if type(sig) is not dict or set(sig)!={"key_id","signature"}: raise ValueError("root signature schema")
        kid=sig["key_id"]; _hex(sig["signature"],HEX128)
        if kid not in roots or kid in ids: raise ValueError("untrusted or duplicate root")
        try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(roots[kid]["public_key"])).verify(bytes.fromhex(sig["signature"]),TAG+canonical_bytes(b))
        except InvalidSignature as exc: raise ValueError("invalid root signature") from exc
        ids.append(kid)
    if ids!=sorted(ids): raise ValueError("noncanonical signature ordering")
    return {"body":b,"checkpoint_id":content_id(checkpoint),"signatures":len(ids)}

class Custody:
    """SQLite transaction prevents racing epoch/replay writers on this database.

    A caller must preserve expected_tip outside the DB to detect restored or
    rewritten snapshots. Separate DBs are not a consensus service.
    """
    def __init__(self,path,anchor):
        self.anchor=deepcopy(validate_anchor(anchor))
        self.db=sqlite3.connect(path,timeout=30,isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS metadata (slot INTEGER PRIMARY KEY CHECK(slot=1), anchor TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS epochs (epoch INTEGER PRIMARY KEY, checkpoint_id TEXT UNIQUE NOT NULL, run_id TEXT UNIQUE NOT NULL, payload BLOB NOT NULL)")
        self.db.execute("INSERT OR IGNORE INTO metadata VALUES(1,?)",(content_id(self.anchor),))
        if self.db.execute("SELECT anchor FROM metadata WHERE slot=1").fetchone()[0]!=content_id(self.anchor):
            self.db.close(); raise ValueError("external trust anchor mismatch")
    def close(self): self.db.close()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
    def _audit(self,expected_tip):
        _hex(expected_tip)
        prev=ZERO;revoked=set();runs=set();epoch=0;count=0
        for seq,cid,run,raw in self.db.execute("SELECT epoch,checkpoint_id,run_id,payload FROM epochs ORDER BY epoch"):
            q=parse_json(raw);v=verify_checkpoint(self.anchor,q);b=v["body"]
            if seq!=epoch+1 or cid!=v["checkpoint_id"] or run!=b["run_id"] or b["epoch"]!=seq or b["previous"]!=prev or run in runs or not revoked<=set(b["revoked"]):
                raise ValueError("broken chain, replay or revoked key reactivation")
            prev=cid;revoked=set(b["revoked"]);runs.add(run);epoch=seq;count+=v["signatures"]
        if prev!=expected_tip: raise ValueError("external checkpoint mismatch")
        return {"epoch":epoch,"tip":prev,"revoked":sorted(revoked),"runs":runs,"root_signatures":count}
    def audit(self,expected_tip):
        self.db.execute("BEGIN")
        try:
            a=self._audit(expected_tip);self.db.execute("COMMIT");a["runs"]=sorted(a["runs"]);return a
        except BaseException:self.db.execute("ROLLBACK");raise
    def admit(self,checkpoint,expected_tip):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            a=self._audit(expected_tip);v=verify_checkpoint(self.anchor,checkpoint);b=v["body"]
            if b["epoch"]!=a["epoch"]+1 or b["previous"]!=a["tip"] or b["run_id"]in a["runs"] or not set(a["revoked"])<=set(b["revoked"]):
                raise ValueError("stale epoch, replay or revocation rollback")
            self.db.execute("INSERT INTO epochs VALUES(?,?,?,?)",(b["epoch"],v["checkpoint_id"],b["run_id"],canonical_bytes(checkpoint)))
            self.db.execute("COMMIT");return v["checkpoint_id"]
        except BaseException:self.db.execute("ROLLBACK");raise
