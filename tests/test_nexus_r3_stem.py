"""Fresh finite-domain and evidence controls for R3 STEM range certification."""
from __future__ import annotations
from fractions import Fraction as Q
import hashlib,json,os,random,unittest
from pathlib import Path
from axiom_loop.nexus import stem_r3 as s
from axiom_loop.nexus import stem_upgrade as r2

REPOS=Path(os.environ.get('NEXUS_REPO_ROOT','../repositories'))
RECEIPT=Path(os.environ.get('NEXUS_R3_STEM_RECEIPT','../output/stem_r3/study.json'))

@unittest.skipUnless(all((REPOS/p).is_dir() for p in r2.PINS),'pinned companions not provided')
class RangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m,_=r2.load({p:str(REPOS/p) for p in r2.PINS})
    def test_exact_rational_range_random_points(self):
        rng=random.Random(920137)
        for law in s.LAWS:
            f=self.m['gtc'].rational_form(('d',r2.trees(law.num),r2.trees(law.den)))
            self.assertTrue(s.domain_check(self.m,f))
            for _ in range(25):
                x=Q(rng.randrange(16,256),64);xe=Q(rng.randrange(1,11),1024)
                lo,hi,_=s.range_value(self.m,f,x,xe)
                for k in range(-8,9):
                    val=r2.exact_y(law,x+k*xe/8)
                    self.assertLessEqual(lo,val);self.assertLessEqual(val,hi)
                oldlo,oldhi=r2.interval_value(self.m['interval'],f,x,xe)
                self.assertLessEqual(oldlo,lo);self.assertLessEqual(hi,oldhi)
    def test_cancelled_pole_rejected(self):
        f=self.m['gtc'].rational_form(('d',r2.trees((-2,1)),r2.trees((-2,1))))
        self.assertFalse(s.domain_check(self.m,f))
        with self.assertRaises(ArithmeticError):s.range_value(self.m,f,Q(2),Q(1,128))
    def test_malformed_exclusion_ledger_still_checks_denominator(self):
        f=((Q(1),),(Q(-2),Q(1)),(Q(1),))
        self.assertFalse(s.domain_check(self.m,f))
        with self.assertRaises(ArithmeticError):s.range_value(self.m,f,Q(2),Q(1,128))
    def test_contradictory_evidence_refused(self):
        f=self.m['gtc'].rational_form(('d',r2.trees((0,1)),r2.trees((1,))))
        ok,_=s.eval_panel(self.m,f,[{'x':Q(1),'xe':Q(1,4),'lo':Q(9,10),'hi':Q(11,10)}])
        self.assertFalse(ok)

@unittest.skipUnless(RECEIPT.is_file() and RECEIPT.stat().st_size>0,'run R3 first')
class EvidenceTests(unittest.TestCase):
    def test_frozen_and_negative_controls(self):
        r=json.loads(RECEIPT.read_bytes())
        self.assertTrue(r['passed'])
        self.assertEqual(len(r['runs']),24)
        self.assertEqual(r['fixture_commitment'],r2.digest([a['input_hashes'] for a in r['runs']]))
        for row in r['runs']:
            self.assertEqual(row['input_hashes'],{k:r2.digest(v) for k,v in row['fixture'].items()})
        self.assertEqual(r['totals']['r3']['wrong_admitted'],0)
        self.assertGreater(r['totals']['r3']['verified_exact'],r['totals']['r2']['verified_exact'])
        self.assertTrue(all(c['refused'] for c in r['controls']))
        self.assertFalse(r['r2_noisy_cubic_replay']['r3']['admitted'])
        if 'independent_holdout' in r:
            h=r['independent_holdout'];self.assertEqual(h['fixture_commitment'],r2.digest([a['input_hashes'] for a in h['rows']]))
            self.assertEqual(h['totals']['r3']['wrong_admitted'],0)
            self.assertGreaterEqual(h['totals']['r3']['verified_exact'],h['totals']['r2']['verified_exact'])
        if 'range_challenge' in r:
            self.assertEqual(r['range_challenge']['r2_admitted'],0)
            self.assertEqual(r['range_challenge']['r3_admitted'],24)
        from axiom_loop.nexus.contract import validate_receipt
        for row in r['runs']:
            if row['r3']['canonical_form'] is not None:
                validate_receipt(row['receipt'],row['problem'],row['candidate'])
                self.assertEqual(row['receipt']['status'],'pass' if row['r3']['admitted'] else 'fail')
