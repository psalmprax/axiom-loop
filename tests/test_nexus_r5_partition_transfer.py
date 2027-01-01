"""Dependent selected R5 circuit/layout cache replay."""
import json
import os
from pathlib import Path
import unittest
from axiom_loop.nexus import partition_r5_transfer as t
from axiom_loop.nexus import geometry_r3 as g

class R5PartitionTransferTests(unittest.TestCase):
    def test_selected_payload_tamper(self):
        rows=g.fixture()["rows"]
        obj=json.loads(json.dumps(rows));obj[0]["payload"]["source_tensor"][0][0]^=1
        with self.assertRaises(ValueError):t.audit_selected(rows,obj)
    def test_optional_actual_selected_replay(self):
        path=os.environ.get("NEXUS_R5_PARTITION_TRANSFER_RECEIPT")
        if not path:self.skipTest("dependent actual geometry receipt not supplied")
        d=json.loads(Path(path).read_text());self.assertTrue(d["passed"])
        self.assertEqual(d["actual_layout_lifts"],128)
        self.assertEqual(d["actual_literal_native_gate_replays"],20480)
        self.assertEqual(d["actual_full_rank_transform_checks"],512)
        for row in d["rows"]:
            self.assertTrue(row["stale_prior_cache_refused"])
            self.assertEqual(row["wrong_layout_requests_refused"],64)
            if row["gate_artifact_changed"]:self.assertTrue(row["substituted_old_gate_refused"])
            for x in row["prior_stabilizer_member_rechecks"]:
                self.assertEqual(x["fixes_selected_terms"],x["same_cache_key"])

if __name__=="__main__":unittest.main()
