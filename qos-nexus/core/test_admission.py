import json,tempfile
from pathlib import Path
import pytest
import admission as a
from campaign import ROOT,c
from ledger_run import DB,Ledger,problem

def test_actual_integration_and_resume():
    d=a.read(a.OUT/"integration-receipt.json")
    assert d["passed"] and d["incumbent"]["arithmetic"]["metrics"]=={"gates":43802950,"toffoli_like":1146400}
    assert d["incumbent"]["phase"]["challenger_products"]==16
    assert d["incumbent"]["tensor"]["metrics"]["new_peak_rss_bytes"]==2490368
    for v in d["contract_envelopes"].values():c.validate_receipt(v["receipt"],problem()["problem"],v["candidate"])
    with Ledger(DB)as l:
        anchored=l.audit(anchor=d["ledger_tip"]);assert anchored
        assert l.totals()=={"cap":7,"spent":7,"reserved":0,"available":0}
    assert a.run_all()==d
def test_foreign_campaign_refused(tmp_path):
    # Evidence paths must reside under current trusted workspace; use an actual
    # temporary subdirectory there to exercise campaign matching, not path escape.
    with tempfile.TemporaryDirectory(dir=a.D) as td:
        p=Path(td)/"foreign.json";p.write_text(json.dumps({"passed":True,"problem_id":"0"*64}))
        with pytest.raises(a.Refusal):a.bind(p)
def test_wrong_native_identity_refused():
    actual=a.read(a.OUT/"integration-receipt.json")
    ar={t:{"hash":e["candidate"]["result"]["candidate_sha256"],"metrics":{"gates":e["candidate"]["result"]["gates"],"toffoli_like":e["candidate"]["result"]["toffoli_like"]}}for t,e in actual["contract_envelopes"].items()}
    ar["primary"]["hash"]="0"*64
    with pytest.raises(a.Refusal):a.verify_native(a.D/"native/nexus-native.json",ar)
def test_wrong_phase_receipt_refused():
    with tempfile.TemporaryDirectory(dir=a.D) as td:
        p=Path(td)/"receipt.json";d=a.read(a.D/"scientia/results/receipt.json");d["candidate"]["observables"][0]["numerator"]+=1;p.write_text(json.dumps(d))
        with pytest.raises(a.Refusal):a.admit_phase(problem()["problem"],p,a.D/"scientia/results/certificate.json",a.D/"apedp/phase-independent.json")
