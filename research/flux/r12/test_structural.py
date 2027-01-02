import unittest
from copy import deepcopy
from structural import *
from portfolio import discover,portfolio_admitted
class TestStructural(unittest.TestCase):
    def test_inverse(self):
        for r in range(1,4):
            invertible=0
            for b in product(range(1<<r),repeat=r):
                try:i=invert(b)
                except ValueError:continue
                invertible+=1
                self.assertEqual(tuple(apply(x,i) for x in b),tuple(1<<j for j in range(r)))
            self.assertEqual(invertible,{1:1,2:6,3:168}[r])
    def test_known_rank(self):
        # Four-bit maximal LFSR; exact 15-state observation geometry.
        m=Linear(1,((2,4,8,3),(2,4,8,3)),1)
        r=structural(ExactAccess(m.predict,205),Random(99),150,55)
        self.assertTrue(risk_admitted(r))
        self.assertEqual(r["rank"],4)
        self.assertTrue(all(r["model"].predict(w)==m.predict(w) for w in words(A,10)))
        for key,value in {"upper":r["upper"]-1,"rank":3,"reads":r["reads"]+1,"P":(),"S":(),"model":Linear(0,((),()),0),"audit":r["audit"]+(r["audit"][0],)}.items():
            x=deepcopy(r);x[key]=value;self.assertFalse(independent_verify(x))
    def test_rare(self):
        m=lambda w:int(w==(0,)*9)
        r=structural(ExactAccess(m,205),Random(1),150,55)
        self.assertTrue(risk_admitted(r));self.assertNotEqual(r["model"].predict((0,)*9),m((0,)*9))
    def test_portfolio(self):
        for m in (Linear(1,((2,4,8,3),(2,4,8,3)),1),Linear(0,((),()),0)):
            r=discover(ExactAccess(m.predict,205),Random(17))
            self.assertTrue(portfolio_admitted(r))
            self.assertTrue(all(r["model"].predict(w)==m.predict(w) for w in domain()))
    def test_fresh_guard(self):
        a=ExactAccess(lambda w:0,205);a(())
        with self.assertRaises(ValueError):build(a,150)
        with self.assertRaises(ValueError):build(ExactAccess(lambda w:False,205),150)
if __name__=="__main__":unittest.main()
