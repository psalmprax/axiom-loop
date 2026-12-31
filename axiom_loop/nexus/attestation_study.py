"""Re-run actual R1 linked unit parents, then verify signed evidence custody."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import tempfile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .contract import content_id
from .orchestrator import run,source_record,PINS
from .attestation import pubhex,key_id,sign_proposal,sign_verification,verify_graph,validate_policy
import json

PARENTS=[45,46,79,80,83,100]

def run_study(repos:dict)->dict:
    repo_root=Path(repos["axiom-loop"]).parent
    with tempfile.TemporaryDirectory(prefix="nexus-r2-attestation-") as d:
        path=Path(d)/"r1"
        result=run(repo_root,path,ids=PARENTS,workers=3)
        if result["passed"]!=6 or result["pipeline"]["status"]!="pass":
            raise ValueError("actual parent and pipeline replay failed")
        rows=[json.loads((path/f"unit-{i:03}.json").read_bytes())["result"] for i in PARENTS]
        composition=json.loads((path/"pipeline.json").read_bytes())
        rows+=composition["quantum_transfers"]+[composition["nonquantum_transfer"]]
    keys={};entries=[]
    all_sources={}
    def role_key(source,role):
        src=source_record(source,repos)
        all_sources[(src["repository"],src["path"])]=src
        key=(src["repository"],src["revision"],role)
        if key not in keys:
            private=Ed25519PrivateKey.generate()
            public=pubhex(private);kid=key_id(public)
            keys[key]=private
            entries.append({"key_id":kid,"public_key":public,
                "principal":f"local-test:{src['repository']}:{role}","role":role,
                "repository":src["repository"],"revision":src["revision"]})
        return keys[key]
    for row in rows:
        role_key(row["candidate"]["producer"],"producer")
        role_key(row["receipt"]["verifier"],"verifier")
    policy={"schema":"axiom-nexus-trust/1","keys":entries,
            "purpose":"ephemeral independent-role signature protocol fixture; no institutional identity"}
    validate_policy(policy)
    run_id=content_id({"purpose":"actual R1 custody replay","root_commit":PINS["axiom-loop"],"parents":PARENTS})
    nodes=[]
    for row in rows:
        p=row["problem"];a=row["candidate"];r=row["receipt"]
        parents=p["inputs"].get("parent_receipt_ids",[])
        sig=sign_proposal(role_key(a["producer"],"producer"),policy,run_id,p,a,parents)
        vsig=sign_verification(role_key(r["verifier"],"verifier"),policy,run_id,p,a,r,sig,parents)
        nodes.append({"problem":p,"candidate":a,"receipt":r,"parent_receipt_ids":parents,
                      "proposal_attestation":sig,"verification_attestation":vsig})
    audit=verify_graph(nodes,policy,run_id)
    negatives={}
    def reject(name,fn):
        try:fn()
        except (ValueError,TypeError,KeyError):negatives[name]=True
        else:negatives[name]=False
    bad=deepcopy(nodes);bad[-1]["verification_attestation"]["signature"]="0"*128
    reject("forged_signature",lambda:verify_graph(bad,policy,run_id))
    bad=deepcopy(nodes);bad[-1]["parent_receipt_ids"]=[]
    reject("edge_removed",lambda:verify_graph(bad,policy,run_id))
    bad=deepcopy(nodes);bad[-1]["parent_receipt_ids"]*=2
    reject("duplicate_parents",lambda:verify_graph(bad,policy,run_id))
    reject("replay_other_run",lambda:verify_graph(nodes,policy,"a"*64))
    reject("forward_parent",lambda:verify_graph([nodes[-1],*nodes[:-1]],policy,run_id))
    reject("duplicate_receipt",lambda:verify_graph([*nodes,nodes[-1]],policy,run_id))
    bad=deepcopy(nodes);bad[-1]["candidate"]["result"]["unexpected"]=123
    reject("changed_candidate",lambda:verify_graph(bad,policy,run_id))
    bad=deepcopy(policy);bad["keys"].append(deepcopy(bad["keys"][0]))
    reject("duplicate_key",lambda:verify_graph(nodes,bad,run_id))
    bad=deepcopy(policy);bad["keys"][1]["principal"]=bad["keys"][0]["principal"]
    reject("same_principal",lambda:verify_graph(nodes,bad,run_id))
    bad=deepcopy(nodes);bad[-1]["verification_attestation"]["body"]["key_id"]=bad[-1]["proposal_attestation"]["body"]["key_id"]
    reject("wrong_verifier_role",lambda:verify_graph(bad,policy,run_id))
    return {"passed":audit["verified"] and all(negatives.values()),"scope":
            "actual pinned R1 6 parent and 3 composed receipts re-executed; local ephemeral signatures test custody protocol only",
            "sources":list(all_sources.values()),"audit":audit,"negative_controls":negatives,
            "policy":policy,"run_id":run_id,"graph":nodes,"r1_pipeline_sha256":result["pipeline"]["sha256"]}
