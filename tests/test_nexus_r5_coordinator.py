import json
import os
from pathlib import Path
import hashlib
import pytest
from axiom_loop.nexus import r5_orchestrator as r
from axiom_loop.nexus.admission_r5 import verify_run

def test_disjoint_and_dependencies():
    assert len(set(r.TRACKS.values()))==len(r.TRACKS)
    assert r.PRIVATE.isdisjoint(r.HISTORICAL)
    assert r.DEPENDENT[507]=={501,506}
    assert r.DEPENDENT[508]=={502,503}
    for unit,parents in r.DEPENDENT.items():assert unit not in parents

def test_unbound_source_refused():
    with pytest.raises(ValueError):r._source({'path':'../arbitrary','sha256':'0'*64},{},{})
    with pytest.raises(ValueError):r._source({'path':'axiom_loop/nexus/semantic_r5.py','sha256':'0'*64},{},{'semantic_r5.py':'1'*64})

def test_actual_public_receipts():
    d=os.environ.get('NEXUS_R5_OUTPUT')
    if not d:pytest.skip('requires R5 public campaign output')
    root=Path(d);manifest=(root/'manifest.json').read_bytes();report=(root/'report.json').read_bytes()
    expected=json.loads(report)
    info=verify_run(root,expected_tip=expected['ledger_tip'],expected_manifest_sha=hashlib.sha256(manifest).hexdigest(),expected_report_sha=hashlib.sha256(report).hexdigest())
    assert info['admitted_studies']==6 and not info['promoted']
    result=json.loads((root/'study-507.json').read_bytes())['result']
    assert result['counts']['positive_r5']==16 and result['counts']['positive_r4']==0
    assert result['counts']['hole_rejected']==16 and result['counts']['unit_rejected']==16
    assert result['counts']['certificates']==64
