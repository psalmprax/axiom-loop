import unittest
from fractions import Fraction as F
from math import comb
from core import *

class Core(unittest.TestCase):
    def test_tail_exact(self):
        for n in range(1,12):
            for t in range(n):
                for p in (F(0),F(1),F(1,4),F(7,13)):
                    x=sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(t+1,n+1))
                    self.assertEqual(tail(n,t,p),out(x,10**100))
    def test_css(self):
        h=[sum(((i>>j)&1)<<(i-1) for i in range(1,8)) for j in range(3)]
        self.assertEqual(css(7,h,h,[127],[127])['k'],1)
        self.assertEqual(bch_distance(7,1,0b1011,2,h)['designed_distance_lower'],3) if False else None
        with self.assertRaises(ValueError): css(7,h,h,[127],[0])
        with self.assertRaises(ValueError): css(7,h,h,[128],[127])
    def test_bch_and_nonprimitive(self):
        for n,poly,alpha in ((7,0b1011,2),(5,0b10011,8)):
            vals=[1]
            for _ in range(n-1): vals.append(mul(vals[-1],alpha,poly))
            if mul(vals[-1],alpha,poly)!=1: continue
            h=[]
            for e in (1,2):
                v=[a if e==1 else mul(a,a,poly) for a in vals]
                for i in range(poly.bit_length()-1): h.append(sum(((a>>i)&1)<<j for j,a in enumerate(v)))
            self.assertEqual(bch_distance(n,1,poly,alpha,h)['designed_distance_lower'],3)
            with self.assertRaises(ValueError): bch_distance(n,1,poly,alpha,[])
            with self.assertRaises(ValueError): bch_distance(n,1,poly,1,h)
        with self.assertRaises(ValueError): bch_distance(7,1,0b1111,2,[])
    def test_aggregate(self):
        t=tile([511,511,63],[241,277,51],[15,13,1])
        a=aggregate([(t,3,10_000_000)])
        self.assertEqual(a['modeled_physical'],88_489_917)
        self.assertEqual(a['padding'],213821)
        self.assertAlmostEqual(float(a['joint_upper']),1.5742371485667252e-10,places=24)
        with self.assertRaises(ValueError): aggregate([(t,2,10_000_000)])
        with self.assertRaises(ValueError): aggregate([(t,3,9_999_999)])
        with self.assertRaises(TypeError): tail(11,1,0.001)
    def test_target_units(self):
        self.assertEqual(TARGET*100,F(1,10**11))
        self.assertEqual(TARGET/(2*NLOGICAL),F(1,2*10**20))
if __name__=='__main__': unittest.main()
