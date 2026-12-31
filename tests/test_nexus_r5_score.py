"""Public-safe math regression; actual receipt checks optional."""
import json,unittest,gzip
from pathlib import Path
from fractions import Fraction as Q
from research.nexus_r5 import score_admission as s
G=32296623488;C58=34220555621;C52=34220755564
class ScoreTests(unittest.TestCase):
    def test_exact_matched_equal_failures(self):
        for w in (889,887):
            cap,_,exact=s.cap_total(102400,1,w,G)
            x=Q(G*900**2,w**2)
            self.assertTrue(exact);self.assertLess(cap,x);self.assertGreaterEqual(cap+1,x)
    def test_actual_matched_strict_boundaries(self):
        expected={889:{0:967725708,1:1119745919,2:1248044133},887:{0:817600255,1:970306787,2:1099184225}}
        incumbent=s.score_interval(900,1,102400,G)
        for w,rows in expected.items():
            for k,required in rows.items():
                cap,_,_=s.cap_total(102400,k,w,G)
                self.assertEqual(C58-cap,required)
                self.assertTrue(s.score_interval(w,k,102400,cap).b<incumbent.a)
                self.assertTrue(s.score_interval(w,k,102400,cap+1).a>incumbent.b)
    def test_zero_failure_bound_monotonic(self):
        self.assertTrue(s.cp_interval(0,102400).b<s.cp_interval(1,102400).a)
        self.assertTrue(s.cp_interval(0,204800).b<s.cp_interval(0,102400).a)
    def test_invalid_budget_refusal(self):
        with self.assertRaises(ValueError):s.cp_interval(-1,102400)
        self.assertIsNone(s.rep_interval(500,4096))
    def test_projection_and_frozen_modes_differ(self):
        a=s.cap_total(204800,0,889,G,matched=True)
        b=s.cap_total(204800,0,889,G,matched=False)
        self.assertNotEqual(a[0],b[0])
    @unittest.skipUnless((Path(__file__).resolve().parents[1]/'runs/nexus-r5/score-admission.json.gz').exists(),'run audit first')
    def test_actual_receipt_consistency(self):
        r=json.loads(gzip.decompress((Path(__file__).resolve().parents[1]/'runs/nexus-r5/score-admission.json.gz').read_bytes()))
        self.assertTrue(r['passed'])
        self.assertEqual(r['benchmarks']['geo']['failures'],1)
        self.assertEqual(r['benchmarks']['cost58']['active_total'],C58)
        self.assertEqual(r['occurrence_audit']['windows_replayed'],2718)
        self.assertEqual(r['occurrence_audit']['cost58_active_saved_total'],C52-C58)
        if r['r5_component_accounting']:
            self.assertFalse(r['r5_component_accounting']['full_occurrence_verified'])
            self.assertEqual(r['r5_component_accounting']['observed_component_static_T_by_width'],{'889':29252,'887':30772})
