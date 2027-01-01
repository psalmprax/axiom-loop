import os
from pathlib import Path
import json
import pytest
from axiom_loop.nexus import r4_orchestrator as r
from axiom_loop.nexus.orchestrator import file_sha

def test_plan_disjoint():
    assert len(set(r.TRACKS.values()))==len(r.TRACKS)
    assert r.PRIVATE.isdisjoint(r.HISTORICAL)
    assert r.DEPENDENT[407]=={401,406}
    assert r.DEPENDENT[408]=={402,403}

def test_reject_unbound_source():
    with pytest.raises(ValueError):r._source({"path":"../arbitrary","sha256":"0"*64},{},{})
    with pytest.raises(ValueError):r._source({"path":"axiom_loop/nexus/semantic_r4.py","sha256":"0"*64},{},{"semantic_r4.py":"1"*64})

def test_integrated_outputs():
    output=os.environ.get("NEXUS_R4_OUTPUT")
    if not output:pytest.skip("requires integrated R4 output")
    root=Path(output)
    report=json.loads((root/"report.json").read_bytes())
    assert report["failed"]==0 and report["planned"]==report["completed"]==report["passed"]
    assert report["ledger_audit"]["totals"]["reserved"]==0
    tracks={i["unit_id"]:i for i in report["tracks"]}
    assert set(tracks)=={401,402,403,406,407,408}
    for unit in tracks:
        row=json.loads((root/f"study-{unit}.json").read_bytes())
        assert row["evidence_id"]==tracks[unit]["evidence_id"]
        for file,digest in row["artifact_outputs"].items():
            f=root/"study-artifacts"/row["study"]/file
            assert file_sha(f)==digest
    transfer=json.loads((root/"study-407.json").read_bytes())
    assert set(transfer["result"]["parent_evidence_ids"])=={tracks[401]["evidence_id"],tracks[406]["evidence_id"]}

    transfer=json.loads((root/"study-408.json").read_bytes())
    assert set(transfer["result"]["parent_evidence_ids"])=={tracks[402]["evidence_id"],tracks[403]["evidence_id"]}
