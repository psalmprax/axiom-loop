"""Contract-focused semantic equivalence and refusal tests."""
from __future__ import annotations
import hashlib
import unittest
from fractions import Fraction
from axiom_loop.nexus.contract import content_id, rational
from axiom_loop.nexus.semantic import (
    SemanticError, _Field, _bin, _const, _finite_problem, _poly_problem,
    _pow, _var, compare, semantic_form, semantic_id,
)


def source(repo: str) -> dict:
    token = f"synthetic-{repo}".encode()
    return {"repository": f"psalmprax/{repo}", "revision": hashlib.sha1(token).hexdigest(),
            "path": "tests/semantic_fixture.py", "sha256": hashlib.sha256(token).hexdigest()}


class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.src = source("axiom-loop")
        self.src2 = source("science")

    def poly(self, expr, bindings=None, **kwargs):
        return _poly_problem(bindings or [("x", "coordinate")], expr, self.src, **kwargs)

    def test_exact_expansion_and_provenance(self):
        x=_var("x")
        a=self.poly(_pow(_bin("add",x,_const(Fraction(1,2))),2))
        y=_var("other")
        b=_poly_problem([("other","coordinate")],
                        _bin("add",_bin("add",_pow(y,2),y),_const(Fraction(1,4))),self.src2)
        self.assertNotEqual(content_id(a),content_id(b))
        self.assertEqual(semantic_id(a),semantic_id(b))
        self.assertEqual(compare(a,b)["status"],"EXACT_EQUIVALENT")
        self.assertTrue(compare(a,a)["same_syntax"])

    def test_explicit_units_and_context(self):
        length=(1,0,0,0,0,0,0); time=(0,0,1,0,0,0,0); speed=(1,0,-1,0,0,0,0)
        a=self.poly(_bin("div",_var("x"),_const(2,time)),
                    units={"x":list(length)},output_unit=speed)
        b=self.poly(_bin("mul",_const(Fraction(1,2),(0,0,-1,0,0,0,0)),_var("x")),
                    units={"x":list(length)},output_unit=speed)
        self.assertEqual(semantic_id(a),semantic_id(b))
        b["constraints"]=["positive speed"]
        self.assertNotEqual(semantic_id(a),semantic_id(b))
        b["constraints"]=[]
        b["inputs"]["output_unit"]=[0]*7
        self.assertEqual(compare(a,b)["status"],"UNRESOLVED")

    def test_poles_unknown_and_invalid_contract(self):
        x=_var("x"); good=self.poly(x)
        for expr in [_bin("div",x,x),_bin("div",x,_const(0)),_pow(_const(0),0),
                     {"op":"cos","arg":x},_pow(x,13)]:
            p=self.poly(expr)
            self.assertEqual(compare(good,p)["status"],"UNRESOLVED")
            with self.assertRaises(SemanticError):semantic_id(p)
        invalid=dict(good)
        invalid["untyped"]=0.5
        self.assertEqual(compare(good,invalid)["status"],"UNRESOLVED")

    def test_intermediate_coefficient_budget(self):
        enormous = _const(2**4095)
        p=self.poly(_bin("mul",enormous,_const(4)))
        with self.assertRaises(SemanticError):semantic_form(p)

    def test_finite_field_nonbinary_explicit_chart(self):
        for modulus in ([0,1],[1,0,1]):
            f=_Field(3,list(modulus))
            one,zero=f.one,f.zero
            two=f.add(one,one)
            I=[[one,zero],[zero,one]]
            B=[[one,two],[zero,one]]
            A=[[one,two],[one,zero]]
            canonical=_finite_problem(f,A,I,I,["i0","i1"],["o0","o1"],self.src)
            local=f.product(f.product(f.inverse_matrix(B),A),B)
            changed=_finite_problem(f,local,B,B,["i0","i1"],["o0","o1"],self.src2)
            self.assertEqual(semantic_id(canonical),semantic_id(changed))
            changed["inputs"]["input_roles"].reverse()
            self.assertNotEqual(semantic_id(canonical),semantic_id(changed))

    def test_singular_and_ambiguous_role_refuse(self):
        f=_Field(2,[1,1,1]);one,zero=f.one,f.zero
        I=[[one,zero],[zero,one]]
        S=[[one,zero],[one,zero]]
        a=_finite_problem(f,I,I,I,["i0","i1"],["o0","o1"],self.src)
        b=_finite_problem(f,I,S,I,["i0","i1"],["o0","o1"],self.src2)
        self.assertEqual(compare(a,b)["status"],"UNRESOLVED")
        b["inputs"]["input_chart"]=f.tags(I)
        b["inputs"]["input_roles"]=["i0","i0"]
        self.assertEqual(compare(a,b)["status"],"UNRESOLVED")

    def test_no_inferred_role_or_field_isomorphism(self):
        a=self.poly(_var("x"))
        b=self.poly(_var("x"),bindings=[("x","other_role")])
        self.assertNotEqual(semantic_id(a),semantic_id(b))
        b["inputs"]["variables"]=[{"name":"x","role":"coordinate"},{"name":"y","role":"coordinate"}]
        b["units"]["y"]=[0]*7
        self.assertEqual(compare(a,b)["status"],"UNRESOLVED")


if __name__ == "__main__":
    unittest.main()
