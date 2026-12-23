import unittest
import numpy as np
from axiom_loop.investigation.bridge import engine, propose
from axiom_loop.investigation.requery import menu, assessment, acquire, fit
from axiom_loop.research.verify import execute

X = [(3,1,2), (9,-1,0), (5,4), (7,2,7), (-1,3,-4)]
Y = [sorted(x) for x in X]


class BridgeTests(unittest.TestCase):
    def test_native_consistency(self):
        with engine() as exe:
            for bridge, mode in ((False,0),(True,0),(True,1),(True,2),(True,3),(True,4)):
                out=propose(exe, [(X,Y)],depth=2,width=48,budget=15000,bridge=bridge,mode=mode)[0]
                self.assertIn((1,),out['fits'])
                self.assertLessEqual(out['steps'],15000)
            called=[]
            r=acquire(exe,X,Y,[],questions=menu(19,exclude=X),
                      observe=lambda q: called.append(q) or tuple(sorted(q)),
                      depth=2,width=48,budget=15000)
            self.assertTrue(r['restarted'])
            self.assertEqual(len(called),2)
            self.assertEqual(r['provisional'],(1,))
            self.assertTrue(all(execute(r['provisional'],q)==sorted(q) for q in called))

    def test_labels(self):
        q=menu(4,exclude=X)[0]
        self.assertTrue(all(x not in X for x in q))
        p,req,labels=assessment(X,Y,[(1,)],q,lambda q: tuple(sorted(q)))
        self.assertEqual(p,(1,))
        self.assertIsNone(req)
        p,req,labels=assessment(X,Y,[(1,)],q,lambda q: None)
        self.assertIsNone(p)
        self.assertIsNone(req)
        self.assertEqual(labels,[None,None])
        with self.assertRaises(ValueError):
            assessment(X,Y,[],[q[0],q[0]],sorted)

    def test_training_contract(self):
        rng=np.random.default_rng(42)
        x=rng.normal(size=(64,8,12))
        y=rng.normal(size=(64,8,10))
        reward=rng.integers(0,2,size=(64,8)).astype(float)
        for rep in ('raw','predictive','shuffled'):
            enc,weights,ledger=fit(x,y,reward,1,representation=rep,seconds=.005)
            self.assertEqual(set(weights),{'sft','rloo','group'})
            for k,w in weights.items():
                self.assertEqual((enc.encode(x)@w).shape,(64,8))
                self.assertTrue(np.isfinite(w).all())
                self.assertGreater(ledger['arms'][k]['draws'],0)
