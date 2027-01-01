"""Check R3 real-pipeline custody receipts against independently supplied anchor."""
import unittest,os,json,tempfile
from pathlib import Path
from axiom_loop.nexus.attestation_r3 import verify_checkpoint,Custody,ZERO
from axiom_loop.nexus.contract import content_id
OUT=Path(os.environ.get("NEXUS_R3_OUTPUT","nonexistent"))

@unittest.skipUnless((OUT/"study-307.json").is_file(),"R3 custody study not supplied")
class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.r=json.loads((OUT/"study-307.json").read_bytes())["result"]
    def test_quorum_and_graph_commitments(self):
        r=self.r; cps=r["checkpoints"]
        self.assertEqual(len(cps),2)
        self.assertEqual([verify_checkpoint(r["anchor"],q)["signatures"]for q in cps],[2,2])
        self.assertEqual(cps[1]["body"]["previous"],content_id(cps[0]))
        self.assertEqual(r["role_signatures"],36)
    def test_replay_and_revocation(self):
        r=self.r
        self.assertTrue(all(r["negative_controls"].values()))
        self.assertEqual((r["race_winners"],r["race_refused"]),(1,7))
        self.assertEqual(r["rotated_keys"],len(r["audit"]["revoked"]))
        with tempfile.TemporaryDirectory()as d:
            db=Path(d)/"ledger.sqlite"
            with Custody(db,r["anchor"])as c:
                a=c.admit(r["checkpoints"][0],ZERO);b=c.admit(r["checkpoints"][1],a)
                self.assertEqual(c.audit(b),r["audit"])
                with self.assertRaisesRegex(ValueError,"external checkpoint"):c.audit(a)
