import unittest
from axiom_loop.quantum.verified_resource_portfolio import verify_local_candidate,evaluate_verified_portfolio,cancel_commuting_involutions
X=('X',(0,),None,None); Z=('Z',(0,),None,None); Y=('X',(1,),None,None); N=('NEG',(),None,None)

def cand(gates):return dict(width=2,encode=(),operations=gates,decode=(),input_physical_to_original=(0,1),output_physical_to_original=(0,1))
class VerifiedPortfolioTests(unittest.TestCase):
    def test_commuting_cancel(self):
        self.assertEqual(cancel_commuting_involutions([X,Y,X],2),(Y,))
        self.assertEqual(cancel_commuting_involutions([X,Z,X],2),(X,Z,X))
        self.assertEqual(cancel_commuting_involutions([N,N],2),())
    def test_fake_checker_phase_and_value(self):
        for gates in ([X],[Z],[N]):
            r=evaluate_verified_portfolio(2,[],[],{'liar':(lambda *_:cand(gates),lambda *_:{'verified':True})})
            self.assertTrue(any(x['route']=='liar' for x in r['rejected']))
            self.assertEqual(r['selected'],'source')
    def test_empty_and_large_domain(self):
        with self.assertRaises(ValueError):verify_local_candidate(2,[4],[],cand([]))
        with self.assertRaises(ValueError):verify_local_candidate(13,[],[],cand([]))
    def test_nonzero_unmapped_output(self):
        c=cand([X]);c['output_physical_to_original']=(None,1)
        with self.assertRaisesRegex(ValueError,'output scratch'):verify_local_candidate(2,[],[],c)
    def test_guard_rejected(self):
        with self.assertRaises(ValueError):verify_local_candidate(2,[],[('X',(0,),None,1)],cand([]))
    def test_noninferior_and_width_scope(self):
        r=evaluate_verified_portfolio(2,[],[X,Y,X],{})
        self.assertEqual(r['selected'],'commuting_cancel');self.assertEqual(r['selected_cost']['operations'],1)
        self.assertFalse(r['competition_promotion']);self.assertEqual(r['interface_width'],2)
