import os,json,unittest
from pathlib import Path
from fractions import Fraction as Q
import sympy as sp
import motives as m
BASE=Path(__file__).parent
STAGE=Path(os.environ.get('CONSTANTTERM_STAGE','r6-root/repositories/axiom-loop'))
CHALLENGE=Path(os.environ.get('CONSTANTTERM_CHALLENGE','langlands-r1/input/Challenge.lean'))
OUT=Path(os.environ.get('CONSTANTTERM_MOTIVES_OUTPUT',str(BASE/'final-output')))
COMPACT=Path(os.environ.get('CONSTANTTERM_MOTIVES_COMPACT',str(BASE/'final-compact.json')))
class MotiveTests(unittest.TestCase):
    def test_exact_elliptic_and_eta_examples(self):
        for _,a,ds in m.CURVES:
            eta=m.eta_coeff(ds,48)
            for p in (2,3,5,7,11,13,17,19,23,29,31,37,41,43,47):
                _,ap=m.prime_count(a,p)
                self.assertEqual(ap,eta[p])
                if m.discriminant(a)%p:self.assertTrue(m.exact_ell(ap,p))
                else:self.assertEqual(m.singular_model(a,p)['a_p'],ap)
    def test_quartic_purity_positive_negative(self):
        self.assertTrue(m.quartic_weil(5,0,10)['passed'])
        self.assertFalse(m.quartic_weil(5,0,11)['passed'])
        self.assertFalse(m.quartic_weil(5,-20,80)['passed'])
        self.assertFalse(m.quartic_weil(5,0,-12)['passed'])
    def test_exact_derham_reduction_and_tamper(self):
        f=m.XP**5+2*m.XP+1;p=m.XP**12+m.XP**7-3
        r,w=m.de_rham_reduce(p,f)
        self.assertLess(r.degree(),4)
        args=[sp.Poly(a,m.XP,domain=sp.QQ)for a in (p,r,w,f)]
        self.assertTrue(m.coefficient_replay(*args))
        args[1]+=sp.Poly(1,m.XP,domain=sp.QQ)
        self.assertFalse(m.coefficient_replay(*args))
        with self.assertRaises(ValueError):m.de_rham_reduce(p,m.XP**3)
    @unittest.skipUnless((OUT/'motives-study.json').exists(),'run study first')
    def test_scope_and_exact_replay(self):
        self.assertEqual(m.digest(CHALLENGE),m.CHALLENGE_SHA)
        r=json.loads(COMPACT.read_bytes());self.assertTrue(r['passed'])
        self.assertEqual(set(r['theorems']),set(m.THEOREMS))
        self.assertTrue(all(not v['general_proof']for v in r['theorems'].values()))
        self.assertEqual(r['theorems'][m.THEOREMS[-1]]['status'],'conjunction_not_independent')
        v=m.verify_study_result(r,{'challenge':CHALLENGE,'loop':STAGE,'study_output':OUT})
        self.assertTrue(v['passed']);self.assertEqual(v['point_count_replays'],201)
        self.assertEqual(v['differential_witness_replays'],160)
