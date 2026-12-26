"""Cross-repository R8 contracts and negative controls."""
import csv,json,unittest
from pathlib import Path
import numpy as np
from scientia_x.omega_field_isotopy import discover
from scientia_x.omega_field_rectification import repair
from apedp_dyn.omega_rectification_certificate import verify_repair
from apedp_dyn.omega_evidence_registry import FieldEvidence
from axiom_gtc.omega_trace_projection import projection,scalar_phase
from axiom_gtc.omega_dataflow_frames import compile_shared,compile_bilinear_phase,line_routing_upper_bound
from apedp_dyn.omega_trace_certificate import verify_compiled
from axiom_gtc.omega_interval_allocation import allocate
from apedp_dyn.omega_interval_certificate import verify_allocation
from axiom_loop.research.omega_budgeted_selection import evaluate
from axiom_loop.research.omega_evidence_dag import audit
from axiom_loop.research.omega_confidence_replay import calibrate as confidence
from apedp_dyn.omega_invariant_models import validate_dissipative,fit_model,energy_power,inverse_spectrum
from apedp_dyn.omega_quantum_accounting import repetition_error,spectral_sum_rule
from omega.omega_calibration_benchmark import calibrate,energy_balance
from omega.omega_mutation_panels import run as panels
from scientia_x.omega_multiscale_search import run as search
T=json.loads((Path(__file__).resolve().parents[1]/"docs/evidence/omega-r6-actual-tensor.json").read_text())["tensor"];C=discover(T)
class R8(unittest.TestCase):
    def test_rectified_actual_tensor(self):
        M=[r[:] for r in T];M[0][0]^=1
        r=repair(M,attempts=8,seed=2)
        self.assertEqual(verify_repair(M,r,1)["tensor"],T)
    def test_rectified_bad_receipt(self):
        M=[r[:] for r in T];M[0][0]^=1
        r=repair(M,attempts=8,seed=2)
        r["edits"][0]=(0,0,M[0][0],T[0][0]^2)
        with self.assertRaises(ValueError):verify_repair(M,r,1)
    def test_cache(self):
        f=FieldEvidence();x=f.certify(T,discover);x["certificate"]["left_to_poly"][0]=0
        y=f.certify(T,discover)
        self.assertTrue(y["reused"]);self.assertNotEqual(y["certificate"]["left_to_poly"][0],0);self.assertEqual(f.basis_checks,576)
    def test_shared_rectangular(self):
        p,t=projection(C,12,7)
        for policy in ("original","reverse","greedy","near"):
            self.assertEqual(verify_compiled(T,p,compile_shared(24,12,t,policy=policy))["counts"]["CCX"],84)
    def test_phase(self):
        row,t=scalar_phase(C,7);g=compile_bilinear_phase(T,row)
        self.assertEqual(verify_compiled(T,[row],g,phase=True)["counts"]["CZ"],24)
        self.assertEqual(line_routing_upper_bound(g,24)["logical_two_wire_gates"],len(g))
    def test_interval_clique(self):
        x=[(7,0,3,"HMR"),(8,1,2,"HMR"),(9,3,7,"END")]
        r=allocate(x);self.assertEqual(verify_allocation(x,r)["peak_slots"],2)
        r["allocation"][1]=(*r["allocation"][1][:4],r["allocation"][0][4])
        with self.assertRaises(ValueError):verify_allocation(x,r)
    def test_interval_invalid(self):
        with self.assertRaises(ValueError):allocate([(1,0,4,"END"),(1,2,6,"END")])
    def test_equal_budget(self):
        x=[{"id":i,"tensor_key":str(i//2),"group":"a","costs":{"x":2,"y":1,"z":3}} for i in range(40)]
        r=evaluate(x,2);self.assertEqual(r["fixed_total"],r["adaptive_total"]);self.assertEqual(r["holdout"]%2,0)
    def test_evidence_dependencies(self):
        r=audit({"a":{"status":"verified"},"b":{"status":"proxy","requires":["a"]},"c":{"status":"verified","requires":["b"]}})
        self.assertEqual(r["admitted"],{"a":True,"b":False,"c":False})
        with self.assertRaises(ValueError):audit({"a":{"status":"verified","requires":["b"]},"b":{"status":"verified","requires":["a"]}})
    def test_confidence(self):
        x=[{"id":i,"8":{"votes":i%9,"recovered_original":i%2==0}} for i in range(30)]
        r=confidence(x);self.assertTrue(0<=r["calibrated_brier"]<=1)
    def test_dissipative(self):
        rng=np.random.default_rng(42);x,v=rng.normal(size=(2,80));y=-x-.2*v-.1*x**3
        w=fit_model(x[:50],v[:50],y[:50],(x[50:],v[50:],y[50:]),constrained=True)
        self.assertTrue(validate_dissipative(w));self.assertTrue(np.all(energy_power(x,v,w)<=1e-10))
    def test_quantum_proxy(self):
        self.assertAlmostEqual(repetition_error(.1,"X"),.028)
        self.assertGreater(repetition_error(.1,"Z"),.1)
        self.assertAlmostEqual(spectral_sum_rule()["first_moment"],spectral_sum_rule()["direct_first_moment"])
    def test_calibration_identifiability(self):
        with self.assertRaises(ValueError):calibrate(np.ones(8),np.ones(8),np.arange(8),np.arange(8))
    def test_energy(self):
        self.assertLess(energy_balance()["maximum_balance_error"],1e-6)
    def test_probe_alias(self):
        r=panels([{"start":0,"model":{"tensor":T}}])
        self.assertEqual(r["alias_unseparable"],1)
        self.assertEqual(r["selected_probes"],3)
    def test_catalog_coverage(self):
        D=Path(__file__).resolve().parents[1]/"docs/evidence"
        with (D/"darpa-catalog-20261226.csv").open(encoding="utf-8-sig") as f:original=list(csv.DictReader(f))
        with (D/"darpa-r8-experiment-matrix.csv").open() as f:matrix=list(csv.DictReader(f))
        ids=[r["publication_id"] for r in matrix]
        self.assertEqual(len(ids),79);self.assertEqual(len(set(ids)),79);self.assertEqual(set(ids),{r["publication_id"] for r in original})
        codes={f"D{i:02}" for i in range(1,22)}
        for r in matrix:
            exp=set(filter(None,r["experiment_ids"].split(";")))
            self.assertTrue(exp<=codes)
            self.assertEqual(bool(exp),r["status"] in ("actual_repository_artifact","bounded_software_or_synthetic_proxy"))
    def test_small_comparisons(self):
        self.assertEqual(search(4)["evaluations_per_arm"],128)
        self.assertEqual(inverse_spectrum(4)["seeds"],4)
if __name__=="__main__":unittest.main()
