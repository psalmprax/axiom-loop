"""Actual R1 pipeline + R3 externally anchored custody exercise."""
from __future__ import annotations
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .attestation import pubhex,key_id,sign_proposal,sign_verification
from .attestation_study import run_study as parent_study
from .attestation_r3 import Custody,ZERO,build_checkpoint,verify_checkpoint,root_signature
from .contract import content_id,canonical_bytes
from .orchestrator import file_sha

def _rotate(old, run):
    keys={}; entries=[]
    for oldkey in old["policy"]["keys"]:
        k=Ed25519PrivateKey.generate(); pub=pubhex(k)
        new={**oldkey,"key_id":key_id(pub),"public_key":pub}
        keys[(new["repository"],new["role"])]=k;entries.append(new)
    policy={**old["policy"],"keys":entries}
    nodes=[]
    for n in old["graph"]:
        p,a,r,parents=(n[k] for k in ("problem","candidate","receipt","parent_receipt_ids"))
        ps=sign_proposal(keys[(a["producer"]["repository"],"producer")],policy,run,p,a,parents)
        vs=sign_verification(keys[(r["verifier"]["repository"],"verifier")],policy,run,p,a,r,ps,parents)
        nodes.append({**n,"proposal_attestation":ps,"verification_attestation":vs})
    return policy,nodes

def run_study(repos):
    r2=parent_study(repos)
    if not r2["passed"]:raise ValueError("parent custody failed")
    rs=[Ed25519PrivateKey.generate() for _ in range(3)]
    anchor={"schema":"axiom-nexus-root-anchor/1","purpose":"local three-principal protocol exercise; no institutional identity",
            "threshold":2,"roots":[{"key_id":key_id(pubhex(k)),"public_key":pubhex(k),"principal":f"test-root-{i}","domain":f"test-domain-{i}"}for i,k in enumerate(rs)]}
    one=build_checkpoint(anchor,1,ZERO,r2["policy"],r2["run_id"],r2["graph"],[],rs[:2])
    tip1=content_id(one)
    r2run=content_id({"scope":"R3 rotated role keys","previous":tip1})
    policy,graph=_rotate(r2,r2run)
    revoked=sorted(k["key_id"]for k in r2["policy"]["keys"])
    two=build_checkpoint(anchor,2,tip1,policy,r2run,graph,revoked,rs[1:])
    tip2=content_id(two)
    refused={}
    def reject(name,fn):
        try:fn()
        except (ValueError,TypeError,KeyError):refused[name]=True
        else:refused[name]=False
    bad=deepcopy(one);bad["signatures"]=bad["signatures"][:1]
    reject("quorum_missing",lambda:verify_checkpoint(anchor,bad))
    bad=deepcopy(one);bad["signatures"]=[bad["signatures"][0]]*2
    reject("duplicate_root_signature",lambda:verify_checkpoint(anchor,bad))
    bad=deepcopy(one);bad["signatures"][0]=root_signature(Ed25519PrivateKey.generate(),bad["body"]);bad["signatures"].sort(key=lambda s:s["key_id"])
    reject("untrusted_root",lambda:verify_checkpoint(anchor,bad))
    bad=deepcopy(one);bad["signatures"][0]["signature"]="0"*128
    reject("forged_root_signature",lambda:verify_checkpoint(anchor,bad))
    bad=deepcopy(one);bad["body"]["epoch"]=2
    reject("changed_epoch",lambda:verify_checkpoint(anchor,bad))
    bad=deepcopy(one);bad["graph"]=bad["graph"][:-1]
    reject("graph_truncation",lambda:verify_checkpoint(anchor,bad))
    bad=deepcopy(anchor);bad["roots"][1]["domain"]=bad["roots"][0]["domain"]
    reject("alias_root_domain",lambda:verify_checkpoint(bad,one))
    bad=deepcopy(anchor);bad["purpose"]="substituted anchor"
    reject("anchor_substitution",lambda:verify_checkpoint(bad,one))
    reject("revoked_role_key",lambda:build_checkpoint(anchor,2,tip1,r2["policy"],r2["run_id"],r2["graph"],revoked,rs[:2]))
    with tempfile.TemporaryDirectory(prefix="nexus-r3-custody-")as work:
        db=Path(work)/"custody.sqlite"
        with Custody(db,anchor)as ledger:
            assert ledger.admit(one,ZERO)==tip1
            reject("stale_external_pin",lambda:ledger.audit(ZERO))
            reject("duplicate_epoch",lambda:ledger.admit(one,tip1))
        def race(_):
            with Custody(db,anchor)as ledger:
                try:return ledger.admit(two,tip1)
                except ValueError:return "refused"
        with ThreadPoolExecutor(max_workers=8)as pool: races=list(pool.map(race,range(8)))
        with Custody(db,anchor)as ledger:
            audit=ledger.audit(tip2)
            reject("stale_after_restart",lambda:ledger.audit(tip1))
            replay=build_checkpoint(anchor,3,tip2,policy,r2run,graph,revoked,rs[:2])
            reject("root_signed_run_replay",lambda:ledger.admit(replay,tip2))
            r3run=content_id({"scope":"independent revocation rollback control","previous":tip2})
            rp,rg=_rotate(r2,r3run)
            rollback=build_checkpoint(anchor,3,tip2,rp,r3run,rg,[],rs[:2])
            reject("revocation_rollback",lambda:ledger.admit(rollback,tip2))
            ledger.db.execute("UPDATE epochs SET payload=? WHERE epoch=1",(canonical_bytes(two),))
            reject("altered_database",lambda:ledger.audit(tip2))
        reject("wrong_root_registry",lambda:Custody(db,{**anchor,"purpose":"different externally supplied registry"}))
    result={"passed":all(refused.values()) and races.count(tip2)==1 and races.count("refused")==7 and audit["epoch"]==2,
            "scope":"Actual R1 pipeline re-executed, 2-of-3 locally generated custody roots and rotated role keys; caller-pinned checkpoint prevents stale/altered local history; not external institutional identities or distributed consensus.",
            "sources":r2["sources"]+[{"path":"axiom_loop/nexus/"+name,"sha256":file_sha(Path(__file__).with_name(name))}for name in ("attestation_r3.py","attestation_r3_study.py")],
            "anchor":anchor,"checkpoints":[one,two],"audit":audit,"negative_controls":refused,"contending_writers":len(races),
            "race_winners":races.count(tip2),"race_refused":races.count("refused"),"role_signatures":2*sum(len(q["graph"])for q in (one,two)),
            "pipeline_sha256":r2["r1_pipeline_sha256"],"rotated_keys":len(revoked)}
    return result
