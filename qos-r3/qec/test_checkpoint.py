import json,tempfile,shutil,unittest
from pathlib import Path
from unittest.mock import patch
from fractions import Fraction
from checkpoint import Selector,contract,validate_sources,baseline,digest,atomic,NOISE,PINS

SOURCE=Path(__file__).resolve().parent/"frozen-r2"
if not SOURCE.exists(): SOURCE=Path(__file__).resolve().parents[2]/"qos-r2"/"qec"

class QECCheckpoint(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"state.json"
    def tearDown(self):self.temp.cleanup()
    def test_seed_resume_and_upgrade(self):
        s=Selector(self.path,SOURCE,contract(100000))
        with patch.object(s,"recompute",side_effect=AssertionError("frozen trial must not run")):
            r=s.run([(11,28)],max_new=0)
        self.assertEqual(r["frozen_attempts_reused"],24)
        self.assertEqual(r["fresh_proofs_executed"],0)
        self.assertEqual(r["incumbent"]["physical_per_logical"],241)
        old=Fraction(r["incumbent"]["joint_upper"])
        stop=s.run([(11,30),(9,30)],max_new=1)
        self.assertEqual(stop["fresh_proofs_executed"],1)
        self.assertLess(Fraction(stop["incumbent"]["joint_upper"]),old)
        resumed=s.run([(11,30),(9,30)],max_new=1)
        self.assertEqual(resumed["fresh_proofs_executed"],1)
        self.assertEqual(resumed["already_committed_attempts_skipped"],1)
        self.assertEqual(resumed["incumbent"],stop["incumbent"])
        with patch.object(s,"recompute",side_effect=AssertionError("committed attempt must not re-run")):
            done=s.run([(11,30),(9,30)])
        self.assertEqual(done["fresh_proofs_executed"],0)
        self.assertEqual(done["already_committed_attempts_skipped"],2)
        self.assertTrue(s.audit_fresh())
    def test_contract_mismatch(self):
        Selector(self.path,SOURCE,contract(100000)).run()
        with self.assertRaisesRegex(ValueError,"scope"):
            Selector(self.path,SOURCE,contract(10000000)).run()
        with self.assertRaisesRegex(ValueError,"noise"):
            contract(100000,{**NOISE,"readout":"1/500"})
        with self.assertRaisesRegex(ValueError,"noise"):
            contract(100000,{**NOISE,"independent_faults":1})
        with self.assertRaisesRegex(ValueError,"target"):
            contract(100000,target="1/1000")
    def test_source_mutation(self):
        altered=Path(self.temp.name)/"evidence";altered.mkdir()
        for n in PINS:shutil.copyfile(SOURCE/n,altered/n)
        (altered/"tiebound_receipt.json").write_text("{}")
        with self.assertRaisesRegex(ValueError,"source pin mismatch"):
            Selector(self.path,altered,contract(100000)).run()
    def test_state_mutation_and_resealed_false_incumbent(self):
        s=Selector(self.path,SOURCE,contract(100000));s.run()
        original=json.loads(self.path.read_text())
        obj=json.loads(self.path.read_text());obj["state"]["incumbent"]["physical_per_logical"]=1
        atomic(self.path,obj)
        with self.assertRaisesRegex(ValueError,"commitment"):
            s.run()
        # Even with outer digest recomputed, incumbent is independently derived
        # from trusted evidence and proof ledger.
        obj["state_sha256"]=digest(obj["state"]);atomic(self.path,obj)
        with self.assertRaisesRegex(ValueError,"incumbent"):
            s.run()
        atomic(self.path,original);self.assertEqual(s.run()["fresh_proofs_executed"],0)
    def test_proof_artifact_mutation(self):
        s=Selector(self.path,SOURCE,contract(10000000))
        r=s.run([(13,30)])
        self.assertEqual(r["incumbent"]["physical_per_logical"],337)
        p=s.artifact_path(r["incumbent"]["id"])
        obj=json.loads(p.read_text());obj["proofs"]["x"]["t"]=29;atomic(p,obj)
        with self.assertRaisesRegex(ValueError,"artifact fingerprint"):
            s.run()
    def test_actual_weighted_trial_proof_reuse(self):
        r,_=validate_sources(SOURCE)
        for width,d in [(100000,11),(10000000,13)]:
            attempts=baseline(contract(width),r)
            self.assertEqual(len(attempts),24)
            self.assertTrue(any(x["args"]["distance"]==d and x["passed"] for x in attempts))
            self.assertFalse(any(x["args"]["distance"]<d and x["passed"] for x in attempts))

if __name__=="__main__":unittest.main()
