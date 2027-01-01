"""R2 evidence and no-promotion regression checks from actual integrated run."""
import json,os,unittest,hashlib
from pathlib import Path
from axiom_loop.nexus.attestation import verify_graph
from axiom_loop.nexus.contract import validate_receipt
from axiom_loop.nexus.ledger import Ledger

ROOT=Path(os.environ.get("NEXUS_R2_OUTPUT","nonexistent"))

@unittest.skipUnless((ROOT/"report.json").is_file(),"R2 run output not provided")
class CompositionTests(unittest.TestCase):
    def load(self,i):
        return json.loads((ROOT/f"study-{i}.json").read_bytes())["result"]
    def test_signed_custody_and_rejections(self):
        r=self.load(207)
        self.assertEqual(verify_graph(r["graph"],r["policy"],r["run_id"]),r["audit"])
        self.assertEqual(r["audit"]["verified_signatures"],18)
        self.assertTrue(all(r["negative_controls"].values()))
    def test_measurement_and_semantic_handoff(self):
        r=self.load(208)
        self.assertEqual(r["exact_law_duplicate_pairs"],3)
        self.assertEqual(r["rational_declined_pairs"],5)
        self.assertTrue(r["refused_noisy_cubic_not_promoted"])
        self.assertFalse(r["auto_promoted"])
        self.assertTrue(all(not v["wrong_certificates"]for v in r["metrics"].values()))
        self.assertEqual(r["metrics"]["fixed_split_portfolio"]["qualified"],36)
    def test_stem_admission_and_negative_controls(self):
        r=self.load(206)
        self.assertEqual(r["totals"]["portfolio_integrated"]["verified_exact"],15)
        self.assertEqual(sum(row["receipt"]["status"]=="pass"for row in r["runs"]),15)
        for row in r["runs"]:
            validate_receipt(row["receipt"],row["problem"],row["candidate"])
        self.assertTrue(all(row["refused"]for row in r["controls"]))
    def test_geometry_and_partition(self):
        g=self.load(203);p=self.load(202)
        self.assertEqual(p["analytic_labeled_configurations"],23538138624000)
        self.assertEqual(p["virtual_partition_count"],1000000)
        self.assertEqual([(r["r1_resources"]["cx"],r["r2_resources"]["cx"])for r in g["rows"]],[(517,365),(524,388)])
        self.assertTrue(all(r["signed_anf_exact"] and r["mismatches"]==0 for r in g["rows"]))
    def test_anchored_evidence_and_dependency_links(self):
        r=json.loads((ROOT/"report.json").read_bytes())
        with Ledger(ROOT/"ledger.sqlite")as l:
            self.assertTrue(l.audit(anchor=r["ledger_tip"])["ok"])
            s=l.get_unit(208)
            e=json.loads(l.db.execute("SELECT body FROM evidence WHERE evidence_id=?",(s["result_evidence"],)).fetchone()["body"])
            self.assertEqual(len(e["sources"]),3)
            self.assertTrue(all(l.accepted(i)for i in e["sources"]))
