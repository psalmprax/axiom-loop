"""Dependent and fresh stabilizer audit of actual geometry output."""
from pathlib import Path
import json
from . import partition_r4_transfer as audit
from .orchestrator import file_sha

FIXTURE="49e840c0c5f7a3e9d4b37a5d5509c3a58253ef5e050ab71e345a21cb40e61358"

def run_study(repos):
    out=Path(repos["r4_results_dir"])
    parents={i:json.loads((out/f"study-{i}.json").read_bytes())for i in (402,403)}
    if not all(v["result"]["passed"]for v in parents.values()):raise ValueError("unaccepted dependency")
    f=Path(__file__).with_name("geometry-r4-orbit-fixture.json")
    if file_sha(f)!=FIXTURE:raise ValueError("exploratory factor fixture changed")
    candidates=json.loads(f.read_bytes())
    for row in parents[403]["result"]["rows"]:
        label=row["label"];payload=row["best_payload"]
        candidates.append({"label":label,"name":"selected-r4-"+str(label),"terms":payload["terms"],"selected":True})
    result=audit.audit_candidates(candidates)
    result["parent_evidence_ids"]=sorted(v["evidence_id"]for v in parents.values())
    result["sources"]+= [{"path":"axiom_loop/nexus/"+p.name,"sha256":file_sha(p)} for p in (f,Path(__file__))]
    return result
