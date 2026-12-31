import copy
import unittest

from axiom_loop.nexus.semantic import SemanticError,_poly_problem,_var,_const,_bin,_pow
from axiom_loop.nexus import semantic as r2
from axiom_loop.nexus.semantic_r3 import semantic_form, compare, verify_rational_form
from axiom_loop.nexus.contract import rational

SRC={"repository":"psalmprax/axiom-loop","revision":"a"*40,"path":"tests/test_nexus_r3_semantic.py","sha256":"b"*64}
def p(e,**kw):
    return _poly_problem([("x","a")],e,SRC,**kw)
X=_var("x")

class RationalTests(unittest.TestCase):
    def test_removed_holes_never_admitted(self):
        for e,v in [
            (_bin("div",X,X),_const(1)),
            (_bin("div",_const(0),X),_const(0)),
            (_bin("div",_const(1),_bin("div",_const(1),X)),X),
        ]:
            q=compare(p(e),p(v))
            self.assertEqual(q["status"],"NOT_EQUIVALENT_IN_CONTRACT")
            self.assertIsNone(q["witness"]["left"])
            self.assertIsNotNone(q["witness"]["right"])
            self.assertEqual(q["witness"]["coordinates"]["a"],rational(0))
    def test_repeated_factors_and_inverse_equivalence(self):
        a=_bin("div",X,X)
        b=_bin("div",_pow(X,2),_pow(X,2))
        self.assertEqual(compare(p(a),p(b))["status"],"EXACT_EQUIVALENT")
        self.assertEqual(compare(p(_pow(X,-1)),p(_bin("div",_const(1),X)))["status"],"EXACT_EQUIVALENT")
        self.assertEqual(compare(p(_pow(_bin("div",_const(1),X),0)),p(a))["status"],"EXACT_EQUIVALENT")
    def test_unwitnessed_guard_difference_refuses(self):
        a=_bin("add",_pow(X,2),_const(1))
        self.assertEqual(compare(p(_bin("div",a,a)),p(_const(1)))["status"],"UNRESOLVED")
        self.assertEqual(compare(p(_bin("div",X,X),constraints=["x nonzero"]),p(_const(1),constraints=["x nonzero"]))["status"],"UNRESOLVED")
    def test_tampered_guard_and_value_refuse(self):
        obj=p(_bin("div",X,X));form=semantic_form(obj)
        self.assertTrue(verify_rational_form(obj,form))
        tampered=copy.deepcopy(form)
        tampered["nonzero_guard"]=[{"powers":[0],"coefficient":rational(1)}]
        self.assertFalse(verify_rational_form(obj,tampered))
        tampered=copy.deepcopy(form)
        tampered["numerator"]=[{"powers":[0],"coefficient":rational(2)}]
        self.assertFalse(verify_rational_form(obj,tampered))
    def test_unknown_and_empty_domain_refuse(self):
        for e in [_pow(_const(0),-1),_pow(_const(0),0),_bin("div",X,_const(0)),{"op":"sin","arg":X},_pow(X,13)]:
            self.assertEqual(compare(p(X),p(e))["status"],"UNRESOLVED")
    def test_old_polynomial_still_equivalent(self):
        a=p(_pow(_bin("add",X,_const(1)),2))
        b=p(_bin("add",_pow(X,2),_bin("add",_bin("mul",_const(2),X),_const(1))))
        self.assertEqual(compare(a,b)["status"],r2.compare(a,b)["status"])
        self.assertTrue(verify_rational_form(a,semantic_form(a)))
    def test_context_and_dimensions_never_conflated(self):
        a=p(X);b=p(X,units={"x":[1,0,0,0,0,0,0]},output_unit=(1,0,0,0,0,0,0))
        self.assertEqual(compare(a,b)["status"],"NOT_EQUIVALENT_IN_CONTRACT")
    def test_verifier_refuses_noncanonical_certificate(self):
        a=p(X);f=semantic_form(a)
        f["numerator"] += f["numerator"]
        with self.assertRaises(SemanticError):verify_rational_form(a,f)
