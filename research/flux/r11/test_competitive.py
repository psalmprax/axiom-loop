import unittest
from copy import deepcopy
from competitive import *
from metagenesis import ShotAccess

class TestCompetitive(unittest.TestCase):
    def test_exact_coverage(self):
        checks=0
        for n in range(1,36):
            for k in range(n+1):
                u=max_misses(n,k)
                den=comb(n,k)
                oracle=max(m for m in range(n-k+1) if 20*comb(n-m,k)>=den)
                self.assertEqual(u,oracle)
                for m in range(u+1,n+1):
                    prob=Fraction(comb(n-m,k),den) if n-m>=k else Fraction(0)
                    self.assertLess(prob,Fraction(1,20))
                    checks+=1
                self.assertEqual(required_audit(n,u),next(j for j in range(n+1) if max_misses(n,j)<=u))
        self.assertGreater(checks,10000)

    def test_receipt_mutations(self):
        r=compete(ExactAccess(lambda w:0,32),Random(883))
        self.assertTrue(verify(r))
        self.assertFalse(authorize_risk(r))
        self.assertTrue(authorize_risk(r,Fraction(1,4)))
        mutations={"upper":r["upper"]-1,"unknown_before_audit":r["unknown_before_audit"]+1,
                   "remaining":r["remaining"]+1,"domain_size":512,"confidence_denominator":21,
                   "confidence_numerator":20,"model":None,"mismatches":1,"candidate":-1,
                   "status":"EXACT_HORIZON", "audit":r["audit"]+[r["audit"][0]],
                   "train":r["train"]+[(r["audit"][0][0],0)]}
        for field,value in mutations.items():
            copy=deepcopy(r);copy[field]=value
            self.assertFalse(verify(copy),field)

    def test_extra_family_delay(self):
        # A rare event is invisible throughout the finite audit domain.
        truth=delay_model((0,)*9)
        r=compete(ExactAccess(truth.predict,32),Random(19))
        self.assertTrue(verify(r))
        self.assertEqual(truth.predict((0,)*9),1)
        self.assertEqual(r["model"].predict((0,)*9),0)

    def test_parameter_guard(self):
        a=ExactAccess(lambda w:0,32);a(())
        with self.assertRaises(ValueError): compete(a,Random(9))
        with self.assertRaises(ValueError): compete(ShotAccess(lambda w:0,32),Random(9))
        with self.assertRaises(ValueError): compete(ExactAccess(lambda w:0,32),Random(9),train_budget=True)
        with self.assertRaises(ValueError): compete(ExactAccess(lambda w:False,32),Random(9))

    def test_target_budget(self):
        n=493
        k=required_audit(n,25)
        self.assertLessEqual(max_misses(n,k),25)
        self.assertGreater(max_misses(n,k-1),25)

if __name__=="__main__":unittest.main()
