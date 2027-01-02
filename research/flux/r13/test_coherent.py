import unittest
from random import Random
from fractions import Fraction
from copy import deepcopy
from field import *
from quantum import Circuit
from realize import Access,learn,verify,words
from closure import compress,verify as verify_closure
from compiler import unit,optimize,verify_rewrites
from two_wire import unit as unit2,optimize as optimize2,verify as verify2

class TestCoherent(unittest.TestCase):
    def test_field_external(self):
        from sympy import QQ,sqrt,I as imag,Rational
        field=QQ.algebraic_field(sqrt(2),imag)
        basis=[field.one,field.from_sympy(sqrt(2)),field.from_sympy(imag),field.from_sympy(imag*sqrt(2))]
        def external(x):
            vals=[field.convert(Rational(v.numerator,v.denominator)) for v in (x.a,x.b,x.c,x.d)]
            return sum((a*b for a,b in zip(vals,basis,strict=True)),field.zero)
        rng=Random(6321)
        for _ in range(160):
            x,y=[K(*(Fraction(rng.randrange(-5,6),rng.randrange(1,6)) for _ in range(4))) for _ in range(2)]
            self.assertEqual(external(x*y),external(x)*external(y))
            self.assertEqual(external(x+y),external(x)+external(y))
            if x:self.assertEqual(external(x.inv())*external(x),field.one)
    def test_norm(self):
        c=Circuit(3,(("H",0),("T",0),("CX",0,1),("CZ",1,2),("TD",2)),plus_mask=4)
        rng=Random(5182)
        for _ in range(64):
            w=tuple(rng.randrange(5) for _ in range(8));v=c.state(w)
            self.assertEqual(sum((x.abs2() for x in v),ZERO),ONE)
    def test_learn_receipt(self):
        c=Circuit(2,(("H",0),("CX",0,1)))
        r=learn(Access(c.observe,180),Random(99),2,7,125,55)
        self.assertTrue(verify(r,2,7))
        self.assertTrue(all(r["model"].predict(w)==c.observe(w) for w in words(2,8)))
        for key,val in {"rank":r["rank"]+1,"P":(),"S":(),"bound":r["bound"]-1,"audit":r["audit"]+(r["audit"][0],),"model":None}.items():
            x=deepcopy(r);x[key]=val;self.assertFalse(verify(x,2,7))
    def test_closure(self):
        c=Circuit(4,(("H",0),("T",0)),plus_mask=14)
        r=compress(c);self.assertEqual(r["rank"],2);self.assertTrue(verify_closure(c,r))
        x=deepcopy(r);x["basis"]=x["basis"][:-1];self.assertFalse(verify_closure(c,x))
        for w in words(2,6):self.assertEqual(r["model"].predict(w),c.observe(w))
    def test_phase_and_compiler(self):
        self.assertNotEqual(unit((3,4,3,4)),identity(2))
        self.assertEqual(unit((1,1)),unit((5,)))
        w=(1,1,0,4,0,3,4,3,4)
        v,trace=optimize(w);self.assertTrue(verify_rewrites(w,v,trace))
        self.assertFalse(verify_rewrites(w,(),trace))
        w2=(14,4,14,7,7,1,1,15,15)
        v2,tr2=optimize2(w2,"catalogue");self.assertTrue(verify2(w2,v2,tr2))
        self.assertFalse(verify2(w2,(),tr2))

if __name__=="__main__":unittest.main()
