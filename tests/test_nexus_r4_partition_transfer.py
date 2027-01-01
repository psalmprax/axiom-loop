"""Dependent chart-orbit cross-check tests."""
import json
import os
from pathlib import Path
import unittest
from axiom_loop.nexus import partition_r4 as r
from axiom_loop.nexus import partition_r4_transfer as t
from axiom_loop.nexus import geometry_r3 as g

class R4TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows=g.fixture()["rows"]
        cls.rows=rows
        cls.a,cls.b=[r.terms_to_log(x["payload"]["terms"],x["payload"]["field"]["left_to_poly"])for x in rows]
    def test_exact_transporter_and_conjugate(self):
        for s in (self.a,self.b):
            q=(1234,3333,11)
            d=r.transform_log(s,q)
            found,checks=t.transporters(s,d)
            H,_=r.exact_stabilizer(s)
            self.assertEqual(set(found),{r.group_mul(h,q)for h in H})
            self.assertEqual(checks["anchor_pairs_checked"],504)
    def test_differing_orbit_and_rank(self):
        self.assertEqual(t.transporters(self.a,self.b)[0],())
        self.assertTrue(t.transporters(self.a,self.a[:-1])[1]["rank_mismatch"])
    def test_candidate_bad_tensor_refused(self):
        z=[list(x)for x in self.rows[0]["payload"]["terms"]];z[0][2]^=1
        with self.assertRaises(ValueError):t.audit_candidates([{"label":0,"name":"bad","terms":z}])
    def test_optional_actual_receipt(self):
        path=os.environ.get("NEXUS_R4_PARTITION_TRANSFER_RECEIPT")
        if not path:self.skipTest("dependent actual geometry receipt not supplied")
        d=json.loads(Path(path).read_text());self.assertTrue(d["passed"])
        self.assertTrue(d["changed_factor_tamper_refused"])
        self.assertTrue(all(x["exact_source_tensor"] and x["nonmember_rejected"]for x in d["rows"]))
        for x in d["rows"]:
            if x["label"]==1 and x["stabilizer_order"]==1:
                self.assertFalse(any(y["equal"]for y in x["stale_incumbent_members"]))
        self.assertEqual(sum(len(x["members"])for x in d["orbit_classes"]),len(d["rows"]))

if __name__=="__main__":unittest.main()
