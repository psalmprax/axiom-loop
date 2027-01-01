import copy
import unittest
from axiom_loop.nexus.semantic import SemanticError,_poly_problem,_var as V,_const as C,_bin as B,_pow as P
from axiom_loop.nexus.semantic_r4 import compare,certify,verify_certificate
from axiom_loop.nexus.contract import rational

S={"repository":"psalmprax/axiom-loop","revision":"a"*40,"path":"tests/test_nexus_r4_semantic.py","sha256":"b"*64}
x,y=V("x"),V("y")
def p(e,dom=None,*,vars=None,domain="rational",constraints=None):
    a=_poly_problem(vars or [("x","a")],e,S,constraints=constraints)
    a["domain"]=domain
    if dom is not None:a["inputs"]["nonzero_domain"]=dom
    return a
def f(e):return B("div",e,e)
class R4Tests(unittest.TestCase):
    def test_strictly_positive_even(self):
        a,b=p(f(B("add",P(x,4),C(1)))),p(C(1))
        self.assertEqual(compare(a,b)["status"],"EXACT_EQUIVALENT")
        c=certify(a);self.assertEqual(c["discarded"][0]["proof"]["kind"],"positive_even_monomials")
        self.assertTrue(verify_certificate(a,c))
    def test_coupled_quadratic(self):
        g=B("add",B("add",P(B("add",x,y),2),P(y,2)),C(1))
        a,b=p(f(g),vars=[("x","a"),("y","b")]),p(C(1),vars=[("x","a"),("y","b")])
        self.assertEqual(compare(a,b)["status"],"EXACT_EQUIVALENT")
        c=certify(a);self.assertEqual(c["discarded"][0]["proof"]["kind"],"positive_quadratic_squares")
        corrupt=copy.deepcopy(c);corrupt["discarded"][0]["proof"]["constant"]=rational(2)
        self.assertFalse(verify_certificate(a,corrupt))
    def test_irrational_zero_not_rational_zero(self):
        a,b=p(f(B("sub",P(x,2),C(2)))),p(C(1))
        self.assertEqual(compare(a,b)["status"],"EXACT_EQUIVALENT")
        c=certify(a);self.assertEqual(c["discarded"][0]["proof"]["kind"],"rational_root_theorem")
        c["discarded"][0]["proof"]["checked_roots"]-=1
        self.assertFalse(verify_certificate(a,c))
    def test_rational_holes_preserved(self):
        a,b=p(f(B("sub",P(x,2),C(4)))),p(C(1))
        self.assertEqual(compare(a,b)["status"],"NOT_EQUIVALENT_IN_CONTRACT")
        c=certify(a);self.assertEqual(len(c["kept"]),2)
    def test_mixed_guard(self):
        g=B("mul",x,B("sub",P(x,2),C(3)))
        self.assertEqual(compare(p(f(g)),p(f(x)))["status"],"EXACT_EQUIVALENT")
        self.assertEqual(compare(p(f(g)),p(C(1)))["status"],"NOT_EQUIVALENT_IN_CONTRACT")
    def test_explicit_domain_entailment(self):
        self.assertEqual(compare(p(f(x)),p(C(1),[P(x,2)]))["status"],"EXACT_EQUIVALENT")
        self.assertEqual(compare(p(C(1),[x]),p(C(1)))["status"],"NOT_EQUIVALENT_IN_CONTRACT")
        a=p(C(1),[x]);c=certify(a);c["kept"]=[]
        self.assertFalse(verify_certificate(a,c))
    def test_opaque_context_and_symbolic_refuse(self):
        self.assertEqual(compare(p(f(x),constraints=["x nonzero"]),p(C(1),constraints=["x nonzero"]))["status"],"UNRESOLVED")
        g=B("sub",P(x,2),C(2))
        self.assertEqual(compare(p(f(g),domain="symbolic"),p(C(1),domain="symbolic"))["status"],"UNRESOLVED")
    def test_malformed_predicate_and_zero_refuse(self):
        for h in [C(0),B("div",C(1),x),{"op":"sin","arg":x},P(x,13)]:
            self.assertEqual(compare(p(C(1),[h]),p(C(1)))["status"],"UNRESOLVED")
    def test_false_nonvanishing_proof_refused(self):
        a=p(f(x));c=certify(a)
        c["discarded"]=[{"factor":c["kept"].pop(),"proof":{"kind":"positive_even_monomials"}}]
        self.assertFalse(verify_certificate(a,c))
