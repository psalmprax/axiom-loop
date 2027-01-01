import json,os,hashlib
from pathlib import Path
import pytest
from axiom_loop.nexus import r6_orchestrator as r
from axiom_loop.nexus.admission_r5 import verify_run

def test_disjoint_tracks_and_dependencies():
    assert len(set(r.TRACKS.values()))==len(r.TRACKS)
    assert r.PRIVATE=={604,607} and r.HISTORICAL=={605}
    assert r.DEPENDENT=={608:{602,603}}

@pytest.mark.skipif(not os.environ.get('NEXUS_R6_OUTPUT'),reason='actual R6 run not supplied')
def test_actual_public_receipts():
    p=Path(os.environ['NEXUS_R6_OUTPUT']);m=(p/'manifest.json').read_bytes();v=(p/'report.json').read_bytes();d=json.loads(v)
    r=verify_run(p,expected_tip=d['ledger_tip'],expected_manifest_sha=hashlib.sha256(m).hexdigest(),expected_report_sha=hashlib.sha256(v).hexdigest());assert r['admitted_studies']==4 and not r['promoted']
    by={t['unit_id']:t['evidence_id']for t in d['tracks']};t=json.loads((p/'study-608.json').read_bytes())['result']
    assert t['passed'] and set(t['parent_evidence_ids'])=={by[602],by[603]}
