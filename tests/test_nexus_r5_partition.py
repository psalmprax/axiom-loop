"""Exact physical-layout partition and cache safety regressions."""
import json
import os
from pathlib import Path
import unittest
from axiom_loop.nexus import partition_r5 as r
from axiom_loop.nexus import partition as p
from axiom_loop.nexus import geometry_r3 as g
from axiom_loop.nexus import geometry_upgrade as gu

class R5PartitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows=g.fixture()["rows"]
        cls.plans=[r.CompilePlan(x["payload"]["terms"],x["payload"]["field"]["left_to_poly"],x["payload"]["source_tensor"])for x in rows]
    def test_exact_cardinalities_and_large_rank(self):
        for i,plan in enumerate(self.plans):
            self.assertEqual(plan.space.size,(201228300,67076100)[i]*r.LAYOUT_COUNT)
            s=plan.space
            for z in [0,s.size-1,r.LAYOUT_COUNT,r.LAYOUT_COUNT-1]:
                j=s.unrank(z);self.assertEqual(s.rank(j),z)
                for q in s.orbit.aliases(s.orbit.rank(j.chart)):
                    self.assertEqual(s.rank(r.LayoutJob(q,j.left,j.right,j.output)),z)
            last=p.partition_interval(s.size,1000000,999999)
            self.assertEqual(last.stop,s.size);self.assertEqual(p.partition_owner(s.size,1000000,s.size-1),999999)
        self.assertEqual(r._intersection_certificate()["intersection_members"],[[0,1]])
    def test_distinct_layout_and_literal_relabel(self):
        plan=self.plans[0];j=r.LayoutJob((0,0,0),tuple(reversed(r.IDENTITY)),r.IDENTITY,tuple(reversed(r.IDENTITY)))
        t,T=plan.materialize(j)
        self.assertEqual(r.r4.tensor_from_terms(t),T)
        self.assertNotEqual(T,[list(x)for x in plan.tensor])
        q=r.LayoutJob((0,0,0),r.IDENTITY,r.IDENTITY,r.IDENTITY)
        old=g.fixture()["rows"][0]["payload"]["gates"]
        receipt=plan.cache_receipt(q,old,"0"*64,1,1)
        lifted=plan.lift(j,old,receipt,"0"*64,1,1)
        self.assertEqual(gu.symbolic(lifted),gu.expected_anf(T))
        self.assertEqual(gu.resources(lifted),gu.resources(old))
        self.assertNotEqual(gu.digest(lifted),gu.digest(old))
    def test_wrong_job_and_commitment_refused(self):
        plan=self.plans[1];j=r.LayoutJob((0,0,0),r.IDENTITY,r.IDENTITY,r.IDENTITY)
        q=r.LayoutJob((0,0,0),r.IDENTITY,tuple(reversed(r.IDENTITY)),r.IDENTITY)
        terms,T=plan.materialize(j)
        with self.assertRaises(ValueError):plan.validate_request(q,terms,T)
        old=g.fixture()["rows"][1]["payload"]["gates"]
        rec=plan.cache_receipt(j,old,"0"*64,1,1)
        for field in ("cache_key","gate_sha256","canonical_terms_sha256"):
            with self.assertRaises(ValueError):plan.lift(j,old,{**rec,field:"f"*64},"0"*64,1,1)
        with self.assertRaises(ValueError):plan.lift(j,old,rec,"0"*64,2,1)
        with self.assertRaises(AttributeError):plan.plan_id="tamper"
    def test_stale_hardware_and_schema_controls(self):
        d=r._stale_controls(self.plans,"0"*64)
        self.assertEqual((d["old_stabilizer_order"],d["changed_actual_stabilizer_order"]),(3,1))
        self.assertTrue(d["stale_cache_entry_refused"])
        self.assertTrue(d["hardware_cost_model_refused"])
        self.assertTrue(d["immutable_context_mutation_refused"])
    def test_optional_actual_receipt(self):
        path=os.environ.get("NEXUS_R5_PARTITION_RECEIPT")
        if not path:self.skipTest("R5 partition receipt not supplied")
        d=json.loads(Path(path).read_text());self.assertTrue(d["passed"])
        self.assertEqual(d["native_totals"]["actual_duplicate_claims_refused"],84)
        self.assertEqual(d["native_totals"]["same_gate_digest_matches"],96)
        self.assertEqual(d["native_totals"]["actual_literal_native_gate_replays"],38400)
        self.assertEqual(d["native_totals"]["canonical_cache_compiler_calls"],12)
        self.assertEqual(sum(row["native"]["negative_controls"]["tampered_cache_gate_commitment"]for row in d["rows"]),48)
        self.assertEqual(sum(row["native"]["negative_controls"]["tampered_cache_term_commitment"]for row in d["rows"]),48)

if __name__=="__main__":unittest.main()
