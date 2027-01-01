"""R5 contrast-law and shared-bias certificate regression tests."""
import json,os,random,unittest
from fractions import Fraction as Q
from pathlib import Path
from axiom_loop.nexus import stem_r5 as s
REPOS=Path(os.environ.get('NEXUS_REPO_ROOT','../repositories'))
OUTPUT=Path(os.environ.get('NEXUS_R5_STEM_OUTPUT','../output'))
RECEIPT=OUTPUT/'stem_r5'/'study.json'
@unittest.skipUnless(all((REPOS/p).is_dir()for p in s.r2.PINS),'pinned companions not provided')
class R5Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repos={p:str(REPOS/p)for p in s.r2.PINS};cls.repos['study_output']=str(OUTPUT)
        cls.m,_=s.load(cls.repos)
    def test_exact_contrast_and_absence_controls(self):
        r=s.controls(self.m);self.assertEqual(len(r),9);self.assertTrue(all(c['passed']for c in r))
        a=next(c for c in r if c['control']=='missing_ref_individual_absence')
        self.assertEqual(a['individual']['status'],'not_identified');self.assertEqual(a['contrast']['status'],'bounded')
    def test_robust_rank_20_and_range(self):
        _,_,n,d,b,_=s.fixture([s.DEV[-1]],s.SEED)[1]
        rows=s.calibrate(self.m,b['training'])
        cert=s.rank_cert(self.m,rows)
        self.assertTrue(cert['passed']);self.assertEqual(cert['rank'],20);self.assertLess(Q(cert['neumann_upper_bound']),1)
        f,stats=s.propose(self.m,rows);self.assertIsNotNone(f);self.assertTrue(s.panel(self.m,f,rows)[0])
    def test_domain_and_exact_product(self):
        rng=random.Random(137)
        for _,n,d in s.DEV:
            n={e:Q(v)for e,v in n.items()};d={e:Q(v)for e,v in d.items()};f=s.canonical(self.m,n,d)
            self.assertTrue(s.domain(self.m,f)[0])
            self.assertEqual(s.mul_gtc(self.m['gtc'],n,f[1]),s.mul_gtc(self.m['gtc'],f[0],d))
            for _ in range(10):
                xyz=tuple(Q(rng.randrange(24,128),64)for i in range(3));er=(Q(1,128),)*3
                lo,hi=s.range_value(self.m,f,xyz,er);v=s.ev(n,xyz)/s.ev(d,xyz)
                self.assertLessEqual(lo,v);self.assertLessEqual(v,hi)
    @unittest.skipUnless(RECEIPT.is_file(),'run R5 first')
    def test_complete_replay(self):
        import hashlib
        data=RECEIPT.read_bytes();r=json.loads(data)
        compact={k:v for k,v in r.items()if k not in ('development','independent_holdout')}
        compact.update({k:{'totals':r[k]['totals']}for k in ('development','independent_holdout')});compact['artifact_sha256']=hashlib.sha256(data).hexdigest()
        res=s.verify_study_result(compact,self.repos)
        self.assertTrue(res['passed']);self.assertEqual(res['joint_certificates'],16*109)
        self.assertEqual(res['r5_receipts'],16)
