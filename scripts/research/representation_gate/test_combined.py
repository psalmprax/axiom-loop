import unittest,copy
from combined_gate import combine
from representation_gate import Refusal
class Test(unittest.TestCase):
    def setUp(self):
        self.r=dict(release='fixture',integrity_pass=True,claims_valid=True,scoped_admissions={'a':'exact_scope','b':'finite_validation'})
        self.a=dict(release='fixture',evidence_valid=True,release_eligible=True,promotions_valid=True)
    def test_both_required(self):
        self.assertTrue(combine(self.r,self.a)['release_eligible'])
        self.a['release_eligible']=False;self.assertFalse(combine(self.r,self.a)['release_eligible'])
    def test_wrong_release(self):
        self.r['release']='old';self.assertRaises(Refusal,combine,self.r,self.a)
    def test_blocked_scope(self):
        self.r['scoped_admissions']['b']='blocked';self.assertFalse(combine(self.r,self.a)['release_eligible'])
    def test_false_claim(self):self.r['claims_valid']=False;self.assertFalse(combine(self.r,self.a)['claims_valid'])
    def test_app_promotion_rejected(self):self.a['promotions_valid']=False;self.assertFalse(combine(self.r,self.a)['claims_valid'])
if __name__=='__main__':unittest.main()
