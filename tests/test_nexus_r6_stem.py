"""R6 linked multichannel, span and semantic evidence regression tests."""
import json,os,random,unittest,copy,hashlib
from pathlib import Path
from fractions import Fraction as Q
from axiom_loop.nexus import stem_r6 as s
from axiom_loop.nexus.contract import validate_receipt,ContractError
REPOS=Path(os.environ.get('NEXUS_REPO_ROOT','../repositories'))
OUTPUT=Path(os.environ.get('NEXUS_R6_STEM_OUTPUT','../output'))
RECEIPT=OUTPUT/'stem_r6'/'study.json'
@unittest.skipUnless(all((REPOS/p).is_dir()for p in s.r2.PINS),'pinned companions not provided')
class R6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repos={p:str(REPOS/p)for p in s.r2.PINS};cls.repos['study_output']=str(OUTPUT)
        cls.m,cls.sources=s.r5.load(cls.repos)
    def test_exact_multichannel_and_semantic_controls(self):
        r=s.controls(self.m,self.repos,self.sources);self.assertEqual(len(r),5);self.assertTrue(all(c['passed']for c in r))
        a=next(c for c in r if c['control']=='off_span_plane_alias_semantic_cannot_promote')
        self.assertTrue(a['semantic_equivalence_proved']);self.assertFalse(a['measurement_admitted'])
    def test_sparse_span_proposal(self):
        rng=random.Random(137);l1=({(1,0,0):Q(1)},dict(s.ONE));l2=({(0,1,0):Q(1)},dict(s.ONE))
        f=s.r5.canonical(self.m,*l1);g=s.r5.canonical(self.m,*l2)
        docs=[s.measurement(l1,l2,(2,-3),p,'noisy',rng,'length',target=True)for p in s.TARGET_POINTS]
        rows=[s.calibrate(self.m,d,2)for d in docs]
        old,oldstats=s.r5.propose(self.m,rows)
        self.assertIsNone(old)
        cand,w,stats=s.span_propose(self.m,f,g,rows)
        self.assertEqual(w,[2,-3]);self.assertEqual(stats['training_feasible'],1)
        self.assertTrue(s.r5.panel(self.m,cand,rows)[0])
    def test_inherited_domain_exclusions(self):
        f=s.r5.canonical(self.m,{(1,0,0):Q(1),s.Z:Q(-1)},{(1,0,0):Q(1),s.Z:Q(-1)})
        g=s.r5.canonical(self.m,dict(s.ONE),dict(s.ONE));h=s.combine(self.m,f,g,1,1)
        self.assertFalse(s.r5.domain(self.m,h)[0])
    @unittest.skipUnless(RECEIPT.is_file(),'run R6 first')
    def test_complete_replay_and_detached_ancestry(self):
        data=RECEIPT.read_bytes();r=json.loads(data)
        compact={k:v for k,v in r.items()if k not in ('development','independent_holdout')}
        compact.update({k:{'totals':r[k]['totals']}for k in ('development','independent_holdout')});compact['artifact_sha256']=hashlib.sha256(data).hexdigest()
        res=s.verify_study_result(compact,self.repos)
        self.assertTrue(res['passed']);self.assertEqual(res['anchor_receipts'],24);self.assertEqual(res['target_receipts'],12)
        self.assertEqual(res['semantic_certificates'],24)
        l=r['development']['rows'][0]['target_link'];bad=copy.deepcopy(l['candidate']);bad['result']['anchor_receipt_ids'][0]='0'*64
        with self.assertRaises((ContractError,ValueError)):validate_receipt(l['receipt'],l['problem'],bad)
