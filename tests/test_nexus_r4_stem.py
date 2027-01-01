"""R4 exact bivariate geometry, uncertainty and evidence controls."""
from fractions import Fraction as Q
from pathlib import Path
import json,os,random,unittest
from axiom_loop.nexus import stem_r4 as s
REPOS=Path(os.environ.get('NEXUS_REPO_ROOT','../repositories'))
RECEIPT=Path(os.environ.get('NEXUS_R4_STEM_RECEIPT','../output/stem_r4/study.json'))
@unittest.skipUnless(all((REPOS/p).is_dir()for p in s.r2.PINS),'pinned companions not provided')
class R4Certificates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m,_=s.r2.load({p:str(REPOS/p) for p in s.r2.PINS})
    def test_exact_cross_product_and_range(self):
        rng=random.Random(1376)
        for _,n,d in s.DEV:
            n={e:Q(v)for e,v in n.items()};d={e:Q(v)for e,v in d.items()}
            f=s.canonical(self.m,n,d)
            self.assertTrue(s.domain_check(self.m,f)[0])
            self.assertEqual(s.mul_gtc(self.m['gtc'],n,f[1]),s.mul_gtc(self.m['gtc'],f[0],d))
            for _ in range(25):
                xy=tuple(Q(rng.randrange(24,128),64)for i in range(2));er=(Q(1,128),Q(1,256))
                lo,hi=s.range_value(self.m,f,xy,er)
                for k in (-1,0,1):
                    for j in (-1,0,1):
                        z=(xy[0]+k*er[0],xy[1]+j*er[1]);v=s.evaluate(n,z)/s.evaluate(d,z)
                        self.assertLessEqual(lo,v);self.assertLessEqual(v,hi)
    def test_adverse_controls(self):
        r=s.controls(self.m);self.assertEqual(len(r),10);self.assertTrue(all(c['refused']for c in r))
        near=next(c for c in r if c['control']=='near_diagonal_full_center_rank')
        self.assertEqual(near['rank']['reason'],'interval rank pivot unresolved')
    def test_robust_design_certificate(self):
        _,n,d=s.DEV[3];n={e:Q(v)for e,v in n.items()};d={e:Q(v)for e,v in d.items()}
        doc=s.fixture([('bilinear',n,d)],s.SEED)[1][4]
        r=s.calibrate(self.m,doc['training']);cert=s.rank_cert(self.m,r)
        self.assertTrue(cert['passed']);self.assertEqual(cert['rank'],10)
        self.assertEqual(cert['independent_modular_rank'],10)
        self.assertTrue(all(not Q(a)<=0<=Q(b)for a,b in cert['interval_pivots']))
    def test_cross_degree_unisolvence(self):
        _,n,d=s.DEV[-1];n={e:Q(v)for e,v in n.items()};d={e:Q(v)for e,v in d.items()}
        doc=s.fixture([('ratio',n,d)],s.SEED)[1][4]
        r=s.calibrate(self.m,doc['training']);cert=s.rank_neumann(self.m,r)
        self.assertTrue(cert['passed']);self.assertEqual(cert['rank'],21)
        self.assertTrue(cert['inverse_verified_exact'])
        self.assertLess(Q(cert['neumann_upper_bound']),1)
        self.assertEqual(max(map(Q,cert['row_upper_bounds'])),Q(cert['neumann_upper_bound']))
    def test_malformed_exclusion_still_checks_denominator(self):
        f=({(0,0):Q(1)},{(1,0):Q(1),(0,0):Q(-1)},{(0,0):Q(1)})
        self.assertFalse(s.domain_check(self.m,f)[0])
        with self.assertRaises(ArithmeticError):s.range_value(self.m,f,(Q(1),Q(1)),(Q(1,128),Q(1,128)))
@unittest.skipUnless(RECEIPT.exists() and RECEIPT.stat().st_size>0,'run R4 first')
class R4EvidenceTests(unittest.TestCase):
    def test_locked_panels_and_receipts(self):
        from axiom_loop.nexus.contract import validate_receipt
        r=json.loads(RECEIPT.read_bytes())
        self.assertTrue(r['passed'])
        self.assertTrue(all(v['refused']for v in r['controls']))
        self.assertEqual(r['holdout_lock'],r['independent_holdout']['fixture_commitment'])
        for key in ('development','independent_holdout'):
            a=r[key];self.assertEqual(a['fixture_commitment'],s.r2.digest([z['input_hashes']for z in a['rows']]))
            self.assertEqual(a['totals']['r4']['wrong_admitted'],0)
            if 'robust_cross_degree_rank' in a:
                self.assertEqual(a['robust_cross_degree_rank'],sum(z['cross_degree_observability']['passed']for z in a['rows']))
            self.assertGreater(a['totals']['r4']['verified_exact'],a['totals']['r3_axis_portfolio']['verified_exact'])
            for row in a['rows']:
                self.assertEqual(row['input_hashes'],{k:s.r2.digest(v)for k,v in row['fixture'].items()})
                if row['r4']['canonical_form'] is not None:
                    validate_receipt(row['receipt'],row['problem'],row['candidate'])
                    self.assertEqual(row['receipt']['status'],'pass' if row['r4']['admitted']else 'fail')
