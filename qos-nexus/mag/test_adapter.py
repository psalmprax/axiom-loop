import copy,json,tempfile,unittest
from fractions import Fraction as Q
from pathlib import Path
from unittest.mock import patch
from adapter import *

ROOT=Path(__file__).resolve().parents[2]
MAG=ROOT/"qos-nexus/repos/mag-grav"

class AdapterChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources=load_sources(ROOT);a,r=load_mag(MAG);cls.analyze=staticmethod(a);cls.replay=staticmethod(r)
        cls.result=run_study({"root":ROOT,"mag":MAG})
    def test_exact_campaign(self):
        r=self.result;self.assertTrue(r["passed"]);self.assertEqual(r["campaign_id"],CAMPAIGN)
        self.assertLess(Q(r["qec"]["joint_upper_probability"]),Q(1,2000))
        self.assertEqual(r["qec"]["modeled_physical_qubits"],3370000000)
        self.assertEqual(r["arithmetic"]["virtual_allocated_width"],10000000)
        self.assertEqual(r["qec"]["negative_percent_control"]["certificate"]["status"],"all_declared_models_inconsistent")
        self.assertEqual(r["native_baseline_timing"]["conventional_midpoint_ns"],"111129042")
        self.assertTrue(all(x["observed_range_worst_break_even_reopens"]==3 for x in r["reopen_timing"]))
    def test_mutated_scope_rejected(self):
        for scope,kind in [("hardware","analytic_upper_bound"),("modeled_phenomenological_memory","empirical_whole_10m"),("circuit_all_noise","analytic_upper_bound")]:
            with self.assertRaises(ValueError):qec_claim(scope,kind)
        r=copy.deepcopy(self.sources);r[QEC_PROOF]["contract"]["noise"]["gate"]="1/1000"
        with self.assertRaises(ValueError):qec(r,self.analyze,self.replay)
    def test_unit_and_certificate_mutation(self):
        pair=self.result["qec"]["positive_ledger"]
        for mutation in [lambda x:x["measurements"][0].update(unit="ns"),lambda x:x["balances"][0]["terms"].update(joint_probability="-2")]:
            p=copy.deepcopy(pair["input"]);mutation(p)
            self.assertFalse(self.replay(p,pair["certificate"]))
        bad=copy.deepcopy(pair["certificate"]);bad["models"][0]["certificate"]={}
        self.assertFalse(self.replay(pair["input"],bad))
        f=self.result["qec"]["negative_percent_control"];bad=copy.deepcopy(f["certificate"]);bad["models"][0]["certificate"]={}
        self.assertFalse(self.replay(f["input"],bad))
    def test_native_count_and_timing_mutation(self):
        r=copy.deepcopy(self.sources);r["qos-r4/engine/results/10m-integrated.json"]["gates"]+=1
        with self.assertRaises(ValueError):arithmetic(r,self.analyze,self.replay)
        row=copy.deepcopy(self.sources["qos-r4/proof/output/primary-benchmark.json"]);row["r4_median_ns"]//=1000000000
        with self.assertRaises(ValueError):timing(row,self.analyze,self.replay)
    def test_solver_independent_replay(self):
        from metrology import scalable_ledger as m
        x=self.result["reopen_timing"][0]["observed_range_equal_latency_null"]
        with patch.object(m,"lp_farkas",side_effect=AssertionError),patch.object(m,"exact_echelon",side_effect=AssertionError):
            self.assertTrue(m.replay(x["input"],x["certificate"]))

if __name__=="__main__":unittest.main()
