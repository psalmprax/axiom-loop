import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from axiom_loop.nexus import contract as c
from axiom_loop.nexus.feedback import build_feedback, problem_key
from axiom_loop.nexus.orchestrator import run, pinned_roots,source_record
from axiom_loop.nexus.ledger import Ledger

ROOT=Path(__file__).resolve().parents[1]
REPOS=Path(os.environ.get("NEXUS_REPO_ROOT",ROOT.parent/"repositories"))

def source(name):
    return {"repository":f"psalmprax/{name}","revision":hashlib.sha1(name.encode()).hexdigest(),
            "path":"synthetic-fixture.py","sha256":hashlib.sha256(name.encode()).hexdigest()}

def record(*,objective="dev",status="pass",split="development",x=3):
    a=source("proposer");b=source("verifier")
    p=c.make_problem(domain="integer",inputs={"x":c.integer(x)},objective=objective,
                     assumptions=[],units={},constraints=[],provenance=[a])
    can=c.make_candidate(p,producer=a,result={"y":c.integer(x*x)},provenance=[a])
    rec=c.make_receipt(p,can,verifier=b,status=status,checks=[{"name":"fixture","passed":status=="pass","evidence":{}}],
                       provenance=[b],reason=None if status=="pass" else "synthetic negative control")
    return {"problem":p,"candidate":can,"receipt":rec,"split":split}

class FeedbackTests(unittest.TestCase):
    def test_quarantine_and_explicit_development_trust(self):
        dev=record(x=5);hold=record(x=7,split="evaluation")
        renamed=record(x=7,objective="relabeled eval")
        denied=record(x=8,status="fail")
        trusted=[c.content_id(x["receipt"])for x in (dev,renamed,denied)]
        r=build_feedback([dev,hold,renamed,denied],[problem_key(hold["problem"])],verified_receipt_ids=trusted)
        self.assertEqual(len(r["training"]),1);self.assertEqual(len(r["quarantine"]),3)
        self.assertEqual(build_feedback([dev],[])["quarantine"][0]["reason"],"untrusted_receipt")
        self.assertEqual({x["reason"] for x in r["quarantine"]},{"holdout_quarantined","verification_not_passed"})
        self.assertFalse(r["weights_changed"])
    def test_unregistered_evaluation_and_bad_link_refused(self):
        a=record(split="evaluation")
        with self.assertRaises(ValueError):build_feedback([a],[])
        b=record();b["receipt"]["candidate_id"]="0"*64
        with self.assertRaises(ValueError):build_feedback([b],[])

@unittest.skipUnless((REPOS/"axiom-loop"/".git").exists(),"pinned companion clones not provided")
class CoordinatorTests(unittest.TestCase):
    def test_pins_and_source_tamper(self):
        repos=pinned_roots(REPOS)
        rel="axiom_loop/quantum/model.py"
        raw=(Path(repos["axiom-loop"])/rel).read_bytes()
        from axiom_loop.nexus.orchestrator import PINS
        r={"repository":"psalmprax/axiom-loop","revision":PINS["axiom-loop"],"path":rel,"sha256":hashlib.sha256(raw).hexdigest()}
        self.assertEqual(source_record(r,repos),r)
        for bad in (dict(r,sha256="0"*64),dict(r,path="../model.py"),dict(r,revision="0"*40)):
            with self.assertRaises(ValueError):source_record(bad,repos)
    def test_resume_and_tamper_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"run"
            a=run(REPOS,out,workers=2,ids=[1,17],timeout=30)
            self.assertEqual(a["passed"],2)
            b=run(REPOS,out,workers=2,ids=[1,17],timeout=30)
            self.assertEqual(a["ledger_tip"],b["ledger_tip"])
            self.assertEqual(b["budget"]["spent"],2)
            path=out/"unit-001.json"
            row=json.loads(path.read_bytes());row["elapsed_ms"]+=1
            path.write_bytes(c.canonical_bytes(row))
            rejected=run(REPOS,out,workers=2,ids=[1,17],timeout=30)
            self.assertEqual(rejected["failed"],1)
            self.assertIn("cached artifact differs",rejected["failures"][0]["error"])
