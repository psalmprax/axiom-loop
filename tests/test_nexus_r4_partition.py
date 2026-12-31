"""Actual-decomposition stabilizer and quotient native compiler checks."""
import json
import os
from pathlib import Path
import unittest
from axiom_loop.nexus import partition_r4 as r
from axiom_loop.nexus import partition as p
from axiom_loop.nexus import geometry_r3 as g

class R4OrbitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=g.fixture()["rows"]
        cls.logs=[r.terms_to_log(x["payload"]["terms"],x["payload"]["field"]["left_to_poly"])for x in cls.rows]

    def test_exact_stabilizers_and_cardinalities(self):
        for i,s in enumerate(self.logs):
            H,checks=r.exact_stabilizer(s)
            self.assertEqual(len(H),(1,3)[i]);self.assertEqual(checks["anchor_pairs_checked"],504)
            space=r.OrbitSpace(H)
            self.assertEqual(space.size,(201228300,67076100)[i])
            for h in H:self.assertEqual(r.transform_log(s,h),s)

    def test_reusable_prune_boundary(self):
        row=self.rows[1]["payload"];space,_=r.verified_space(self.logs[1])
        groups=[alias for rank in [0,1,1234567,space.size-1] for alias in space.aliases(rank)]
        plan=r.prune_candidates(row["terms"],row["field"]["left_to_poly"],groups)
        self.assertEqual((plan["raw_count"],plan["unique_count"]),(12,4))
        self.assertEqual(plan["input_to_rank"],[r0 for r0 in [0,1,1234567,space.size-1]for _ in range(3)])

    def test_adversarial_stabilizer_certificate(self):
        s=list(self.logs[1]);l0,r0,o=s[0];s[0]=(l0,r0,(o+1)%r.F)
        H,_=r.exact_stabilizer(s)
        self.assertEqual(H,((0,0,0),))
        with self.assertRaises(ValueError):r.OrbitSpace(((0,0,0),(1,0,0)))

    def test_action_and_direct_mask_transport(self):
        row=self.rows[1]["payload"];s=self.logs[1];cols=row["field"]["left_to_poly"]
        a=(213,3078,11);b=(292,3401,3)
        self.assertEqual(r.transform_log(r.transform_log(s,a),b),r.transform_log(s,r.group_mul(a,b)))
        terms=r.terms_from_log(r.transform_log(s,a),cols)
        self.assertEqual(terms,r._direct_transform(row["terms"],cols,a))
        self.assertEqual(r.tensor_from_terms(terms),row["source_tensor"])

    def test_rank_invalid_and_boundary(self):
        space,_=r.verified_space(self.logs[1])
        for v in [-1,space.size,True]:
            with self.assertRaises(ValueError):space.unrank(v)
        for k in [0,space.size-1,4095,space.step*4095]:
            for alias in space.aliases(k):self.assertEqual(space.rank(alias),k)
        iv=p.partition_interval(space.size,1000000,999999)
        self.assertEqual(iv.stop,space.size)
        self.assertEqual(p.partition_owner(space.size,1000000,space.size-1),999999)

    def test_optional_native_receipt(self):
        path=os.environ.get("NEXUS_R4_PARTITION_RECEIPT")
        if not path:self.skipTest("R4 partition receipt not supplied")
        d=json.loads(Path(path).read_text());self.assertTrue(d["passed"])
        self.assertEqual(d["native_totals"]["actual_calls_avoided_at_equal_coverage"],48)
        self.assertEqual(d["native_totals"]["exact_gate_digest_matches"],96)
        self.assertEqual(d["native_totals"]["actual_literal_native_gate_replays"],25344)
        self.assertTrue(all(x["native"]["all_circuits_exact_dirty_anf"]for x in d["rows"]))
        self.assertEqual(d["distinct_term_multisets_across_two_orbits_analytic"],268304400)

if __name__=="__main__":unittest.main()
