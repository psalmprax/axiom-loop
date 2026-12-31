"""Fresh fixture, transport certificate and matched-budget tests."""
from __future__ import annotations
import hashlib,json,os,tempfile,unittest
from pathlib import Path
from axiom_loop.nexus import learning_r3 as r3
from axiom_loop.nexus import learning_r3_fixtures as fixtures
from axiom_loop.nexus import learning_r3_transfer as transfer

class R3Routing(unittest.TestCase):
    def test_frozen_fixtures(self):
        for split,sha in r3.LOCK.items():
            raw=fixtures.canon(fixtures.make_split(split))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),sha)
        self.assertFalse(set(fixtures.DEV)&set(fixtures.HOLD))
    def test_separate_coverage_commitment(self):
        panel=transfer.panel()
        self.assertEqual(len(panel["cases"]),48)
        self.assertEqual(hashlib.sha256(fixtures.canon(panel)).hexdigest(),transfer.LOCK)
        self.assertEqual(sum(bool(c["corrupted"])for c in panel["cases"]),12)
    def test_transposition_and_budget(self):
        c=fixtures.make_split("structural_holdout")["cases"][0];O=c["observed"]
        self.assertEqual(r3.transpose(r3.transpose(O)),O)
        self.assertEqual(r3.anchor_count(O,0),0)
        self.assertGreater(r3.anchor_count(O,4),0)
        self.assertIn(r3.structural(O)[0][0],(4,5))
        for p in r3.plans(O):
            self.assertLessEqual(len(p),2);self.assertLessEqual(sum(b for a,b in p),8)
    def test_no_anchor_refused_without_calls(self):
        c=next(c for c in fixtures.make_split("structural_holdout")["cases"]if c["family"]=="no_complete_row")
        self.assertEqual(r3.structural(c["observed"]),())
        self.assertEqual(r3.plans(c["observed"]),[()])
    def test_boolean_and_wrong_shape_rejected(self):
        O=[[0]*12 for i in range(12)];O[0][0]=True
        with self.assertRaises(ValueError):r3.validate_observations(O)
        with self.assertRaises(ValueError):r3.validate_observations([[0]])
    def test_no_hidden_truth_fallback(self):
        row={"routes":{"0:1":{"accepted":True,"qualified":False,"attempts":1,"elapsed_ns":0},
                       "2:7":{"accepted":True,"qualified":True,"attempts":7,"elapsed_ns":0}}}
        x=r3.outcome(row,((0,1),(2,7)))
        self.assertEqual(x["calls"],1);self.assertFalse(x["qualified"]);self.assertTrue(x["accepted"])

ROOT=Path(os.environ.get("NEXUS_R3_LEARNING_OUTPUT","nonexistent"))
@unittest.skipUnless((ROOT/"study.json").is_file(),"study output not present")
class R3Evidence(unittest.TestCase):
    def test_actual_evidence(self):
        d=json.loads((ROOT/"study.json").read_text())
        self.assertEqual(d["holdout_cases"],112);self.assertEqual(d["dev_cases"],96)
        self.assertEqual(d["transport_negative_controls"],d["transport_rejected"])
        self.assertGreater(d["transport_rejected"],0)
        self.assertEqual(d["symmetric_transport_controls"],d["symmetric_transport_accepted"])
        self.assertGreater(d["symmetric_transport_accepted"],0)
        self.assertTrue(all(not r["mismatches"]for r in d["entrypoint_replay"].values()))
        self.assertTrue(all(not r["wrong_certificates"]and not r["negative_qualifications"]for r in d["metrics"].values()))
        self.assertEqual(hashlib.sha256((ROOT/"holdout-route-plan.json").read_bytes()).hexdigest(),d["plan_sha256"])
    def test_checkpoint_commitment(self):
        d=json.loads((ROOT/"study.json").read_text())
        m=r3.load_checkpoint(ROOT/"checkpoint.json",d["checkpoint_sha256"])
        self.assertEqual(m["fit_fixture_sha256"],r3.LOCK["development"])
        with tempfile.TemporaryDirectory()as p:
            tamper=Path(p)/"ck.json";tamper.write_bytes((ROOT/"checkpoint.json").read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"commitment"):r3.load_checkpoint(tamper,d["checkpoint_sha256"])

if __name__=="__main__":unittest.main()
