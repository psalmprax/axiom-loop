import unittest
from axiom_loop.investigation.splice import engine,propose
from axiom_loop.research.verify import execute

class SpliceTests(unittest.TestCase):
    def test_repair(self):
        x=[(3,1,2),(9,-1,0),(5,4),(7,2,7),(-1,3,-4)]
        y=[sorted(q) for q in x]
        with engine() as e:
            r=propose(e,[(x,y)],depth=5,width=48,budget=15000)[0]
            self.assertIn((1,),r['fits'])
            self.assertLessEqual(r['steps'],15000)
            self.assertTrue(all(execute(p,q)==v for p in r['fits'] for q,v in zip(x,y)))
