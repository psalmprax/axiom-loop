import copy
import unittest
from axiom_loop.nexus.semantic import _const as C,_var as V,_bin as B,_pow as P,_poly_problem
from axiom_loop.nexus import semantic_r4 as r4, semantic_r5 as r5
from axiom_loop.nexus.contract import rational
S={"repository":"psalmprax/axiom-loop","revision":"a"*40,"path":"tests/test_nexus_r5_semantic.py","sha256":"b"*64}
x,y,z=V("x"),V("y"),V("z")
xy=[("x","a"),("y","b")];xyz=xy+[("z","c")]
def p(e,b=None,**kw):return _poly_problem(b or [("x","a")],e,S,**kw)
def f(e):return B("div",e,e)
def add(*terms):
    out=C(0)
    for t in terms:out=B("add",out,t)
    return out
def mul(c,e):return B("mul",C(c),e)
class R5Tests(unittest.TestCase):
    def assert_new_proof(self,a,b,kind):
        self.assertEqual(r4.compare(a,b)["status"],"UNRESOLVED")
        self.assertEqual(r5.compare(a,b)["status"],"EXACT_EQUIVALENT")
        cert=r5.certify(a)
        self.assertEqual(cert["removed"][0]["proof"]["kind"],kind)
        self.assertTrue(r5.verify_certificate(a,cert))
        return cert
    def test_exact_sturm_and_tamper(self):
        a,b=p(f(add(P(x,4),mul(2,P(x,2)),mul(2,x),C(1048578)))),p(C(1))
        cert=self.assert_new_proof(a,b,"sturm_no_real_roots")
        cert["removed"][0]["proof"]["sequence"][-1][0]=rational(1)
        self.assertFalse(r5.verify_certificate(a,cert))
    def test_modular_rational_root_obstruction(self):
        a,b=p(f(B("sub",P(x,2),C(1048580)))),p(C(1))
        cert=self.assert_new_proof(a,b,"modular_rational_root_obstruction")
        cert["removed"][0]["proof"]["prime"]=4
        self.assertFalse(r5.verify_certificate(a,cert))
    def test_monomial_sos_identity(self):
        e=add(C(1),mul(3,P(x,4)),mul(3,B("mul",P(x,2),P(y,2))),mul(3,P(y,4)),B("mul",P(x,3),y),mul(-1,B("mul",x,P(y,3))))
        a,b=p(f(e),xy),p(C(1),xy)
        cert=self.assert_new_proof(a,b,"positive_monomial_squares")
        cert["removed"][0]["proof"]["squares"][0]["weight"]=rational(-1)
        self.assertFalse(r5.verify_certificate(a,cert))
    def test_off_grid_pole(self):
        a,b=p(f(add(P(x,2),y,C(137))),xy),p(C(1),xy)
        self.assertEqual(r4.compare(a,b)["status"],"UNRESOLVED")
        r=r5.compare(a,b)
        self.assertEqual(r["status"],"NOT_EQUIVALENT_IN_CONTRACT")
        self.assertEqual(r["witness_method"],"exact_rational_fiber_root")
        self.assertIsNone(r["witness"]["left"])
    def test_constructive_value_alias_witness(self):
        a,b=p(B("mul",B("mul",x,B("sub",x,C(1))),add(y,z,C(4))),xyz),p(C(0),xyz)
        self.assertEqual(r4.compare(a,b)["status"],"UNRESOLVED")
        r=r5.compare(a,b)
        self.assertEqual(r["status"],"NOT_EQUIVALENT_IN_CONTRACT")
        self.assertEqual(r["witness_method"],"constructive_polynomial_specialization")
    def test_real_rational_root_cannot_be_pruned(self):
        a,b=p(f(B("sub",P(x,2),C(1300**2)))),p(C(1))
        cert=r5.certify(a)
        self.assertFalse(cert["removed"])
        self.assertEqual(r5.compare(a,b)["status"],"NOT_EQUIVALENT_IN_CONTRACT")
        cert["retained"].pop()
        self.assertFalse(r5.verify_certificate(a,cert))
    def test_symbolic_opaque_refuse(self):
        e=f(B("sub",P(x,2),C(1048580)))
        a,b=p(e),p(C(1));a["domain"]=b["domain"]="symbolic"
        self.assertEqual(r5.compare(a,b)["status"],"UNRESOLVED")
        a,b=p(f(add(P(x,2),y,C(137))),xy,constraints=["opaque domain"]),p(C(1),xy,constraints=["opaque domain"])
        self.assertEqual(r5.compare(a,b)["status"],"UNRESOLVED")
    def test_r4_positive_and_invalid_unchanged(self):
        a,b=p(f(B("add",P(x,2),C(1)))),p(C(1))
        self.assertEqual(r5.compare(a,b)["status"],"EXACT_EQUIVALENT")
        self.assertEqual(r5.compare(p(B("div",C(1),C(0))),b)["status"],"UNRESOLVED")
