from itertools import product
from unittest import TestCase,main
from genesis import infer,close_words
from metagenesis import ExactAccess,ShotAccess,infer_context,audit_operation,Moore,words,EvidenceLimit

class TestMetaGenesis(TestCase):
    def test_hidden_history_repaired(self):
        observe=lambda w:int(len(w)>=2)
        reps,edges=close_words((),(0,),lambda p,a:p+(a,),observe)
        self.assertEqual(len(reps),1)
        r=infer_context(ExactAccess(observe,48),(0,),5)
        self.assertEqual(r.status,"EXACT_HORIZON")
        self.assertEqual(r.horizon,5)
        self.assertTrue(r.counterexamples)
        self.assertEqual(len(r.model.outputs),3)
        self.assertTrue(all(r.model.predict(w)==observe(w) for w in words((0,),5)))
    def test_budget_refusal(self):
        r=infer_context(ExactAccess(lambda w:int(len(w)>=2),2),(0,),5)
        self.assertEqual(r.status,"ABSTAIN")
        self.assertLessEqual(r.reads,2)
        self.assertLess(r.horizon,5)
    def test_unknown_suffix_beyond_horizon(self):
        # The model is correct on all tested words and wrong beyond the horizon.
        observe=lambda w:int(len(w)>=6)
        r=infer_context(ExactAccess(observe,20),(0,),5)
        self.assertEqual(r.status,"EXACT_HORIZON")
        self.assertEqual(r.horizon,5)
        self.assertNotEqual(r.model.predict((0,)*6),observe((0,)*6))
    def test_noisy_ambiguity(self):
        a=ShotAccess(lambda w:int(a.preparations%2),8,.05,(16,32,64,128))
        r=infer_context(a,(0,),2)
        self.assertEqual(r.status,"ABSTAIN")
        self.assertEqual(r.preparations,128)
        self.assertEqual(r.reads,0)
        self.assertEqual(r.horizon,-1)
    def test_all_xor_hidden_mutants(self):
        t,tr=infer(lambda a,b:a^b);missing=set(range(16))-{i for i,_,_ in tr}
        self.assertEqual(len(missing),11)
        for i in missing:
            for v in range(4):
                if v==t[i]:continue
                bad=list(t);bad[i]=v
                r=audit_operation(lambda a,b:bad[4*a+b],16)
                self.assertEqual(r["status"],"EXACT_TABLE")
                self.assertEqual(r["table"],tuple(bad))
                self.assertFalse(r["associative"])
                self.assertTrue(r["contradictions"])
    def test_partial_not_report(self):
        r=audit_operation(lambda a,b:a^b,8)
        self.assertEqual(r["status"],"ABSTAIN")
        self.assertIsNone(r["table"])
    def test_closure_violation_refused(self):
        for invalid in (4,1.0,True,None):
            r=audit_operation(lambda a,b:invalid,16)
            self.assertEqual(r["status"],"ABSTAIN")
            self.assertEqual(r["reads"],1)
    def test_shot_budget_not_pseudo_queries(self):
        a=ShotAccess(lambda w:0,32,.05,(16,32,64,128))
        r=infer_context(a,(0,),3)
        self.assertEqual(r.status,"STATISTICAL_HORIZON")
        self.assertEqual(r.horizon,3)
        self.assertGreater(r.preparations,r.reads)
if __name__=="__main__":main()
