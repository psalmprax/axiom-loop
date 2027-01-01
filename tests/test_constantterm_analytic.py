"""Independent exact analytic diagnostic and source/receipt tests."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction
import hashlib,json,os,sys,unittest,tempfile
import sympy as sp

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/"research/constantterm_bridge"))
import analytic as a

class ExactDiagnostics(unittest.TestCase):
    def test_hermite_sturm_boundary_complex_repeated(self):
        for c,B,want in [([1,-3],4,False),([1,0,1],4,False),([1,-2],4,True),([1,-4,4],4,True),
                         ([1,0,-4],4,True),([1,-5,6],4,False),([1,0,-1],1,True),([1,0,-2],1,False)]:
            v=a.hermite_bound(c,B);self.assertEqual(v["passed"],want);self.assertTrue(v["independent_agreement"])
        with self.assertRaises(ValueError):a.hermite_bound([1,-1],-1)
        with self.assertRaises(ValueError):a.hermite_bound([1,-1],1.0)
    def test_delta_independent_recurrences(self):
        x=a.delta_product(80);self.assertEqual(x,a.delta_differential(80));self.assertEqual(x[1:6],[1,-24,252,-1472,4830])
        self.assertEqual(x[6],x[2]*x[3]);self.assertEqual(x[4],x[2]**2-2**11)
    def test_pair_three_ways_and_dual(self):
        for t,d,u,e in [(2,5,-3,7),(-1,11,4830,5**11),(Fraction(1,2),Fraction(1,4),2,3)]:
            z=a.tensor_factor(t,d,u,e)
            self.assertEqual(z,a.tensor_newton(t,d,u,e));self.assertEqual(z,a.det_factor(sp.kronecker_product(a.companion(t,d),a.companion(u,e))))
            self.assertEqual(a.det_factor(sp.kronecker_product(a.companion(t,d),a.companion(u,e)).inv()),
                             a.tensor_factor(sp.Rational(t)/d,1/sp.Rational(d),sp.Rational(u)/e,1/sp.Rational(e)))
    def test_zero_pole_multiplicities(self):
        self.assertEqual(a.factor_orders((1,-1),(1,-1)),{})
        d=a.factor_orders((1,-2,1),(1,-1));self.assertEqual(sum(d.values()),1)
        with self.assertRaises(ValueError):a.factor_orders((0,),(1,))
    def test_functional_equation_is_not_rh(self):
        valid=a.zeta_elliptic(2,5);invalid=a.zeta_elliptic(6,5)
        self.assertTrue(valid["critical_radius_certified"]);self.assertTrue(valid["functional_equation"])
        self.assertTrue(invalid["functional_equation"]);self.assertFalse(invalid["critical_radius_certified"])
    def test_zeta_exact_independent_real_intervals(self):
        r=a.zeta_real_interval(31,2,128);self.assertTrue(r["intervals_intersect"])
        self.assertLess(a.log_euler_tail(1,257,2),a.log_euler_tail(1,13,2))
        self.assertEqual(a.log_euler_tail(4,31,2),4*a.log_euler_tail(1,31,2))
    def test_spectral_parameter_not_cusp_theorem(self):
        self.assertTrue(a.selberg_parameter(0,0)["quarter_boundary"])
        self.assertFalse(a.selberg_parameter(Fraction(1,4),0)["real_laplacian_at_least_quarter"])
        self.assertTrue(a.selberg_parameter(0,2)["real_laplacian_at_least_quarter"])
        self.assertFalse(a.selberg_parameter(Fraction(1,4),2)["real_laplacian_at_least_quarter"])
    def test_sato_tate_moment_not_local_unitarity(self):
        self.assertEqual([a.st_constant_term(r)for r in range(6)],[1,1,2,5,14,42])
        self.assertNotEqual(a.st_constant_term(1),4)

ROOT=Path(os.environ.get("CONSTANTTERM_ANALYTIC_OUTPUT","nonexistent")).resolve()
CHALLENGE=Path(os.environ.get("CONSTANTTERM_CHALLENGE","nonexistent")).resolve()
@unittest.skipUnless((ROOT/"analytic-study.json").is_file()and CHALLENGE.is_file(),"analytic run receipts not provided")
class ActualEvidence(unittest.TestCase):
    def test_all_seven_source_bound_and_exact_receipts(self):
        d=json.loads((ROOT/"analytic-study.json").read_text())
        self.assertTrue(d["passed"]);self.assertEqual(d["full_general_theorems_proved"],0)
        self.assertEqual(set(d["theorems"]),{"Results."+n for n in a.NAMES})
        self.assertTrue(all(v["source_has_sorry"]and not v["full_theorem_proved"]for v in d["theorems"].values()))
        self.assertIn("Results.artin_type_implies_artin",d["theorems"]["Results.eigenvalueOneQuarter"]["alias_dependencies"])
        r=a.verify_study_result(d,{"study_output":str(ROOT),"challenge":str(CHALLENGE)})
        self.assertTrue(r["passed"]);self.assertEqual(r["spectral_certificates_replayed"],108)
        self.assertEqual(r["pair_factors_replayed"],72);self.assertEqual(r["zeta_intervals_replayed"],16)
    def test_reject_modified_challenge(self):
        with tempfile.TemporaryDirectory()as dd:
            p=Path(dd)/"Challenge.lean";p.write_bytes(CHALLENGE.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"SHA mismatch"):a.declaration_map(p)

if __name__=="__main__":unittest.main()
