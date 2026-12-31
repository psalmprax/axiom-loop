"""Public exact bounded reciprocity regression and negative controls."""
import unittest
from collections import Counter
from fractions import Fraction
from research.constantterm_bridge.reciprocity import (
    CyclotomicGroup,d4_study,quartic_factor_degrees,monodromy_controls,
    primes,expect_refusal,THEOREMS,
)

class ReciprocityTests(unittest.TestCase):
    def test_composite_characters_and_conductors(self):
        for m,expected in [(8,{1:1,4:1,8:2}),(27,{1:1,3:1,9:4,27:12})]:
            g=CyclotomicGroup(m)
            self.assertEqual(Counter(g.conductor(k)for k in g.labels),expected)
            for k in g.labels:
                for p in (2,3,5,7,11,13):
                    self.assertEqual(g.galois_local([k],p)[0],g.automorphic_local([k],p)[0])
    def test_principal_rationals(self):
        g=CyclotomicGroup(72)
        for k in g.labels:
            for x in (Fraction(-216,35),Fraction(20,243),Fraction(-1),Fraction(1,72)):
                self.assertEqual(g.principal_idele(k,x),0)
    def test_inverse_complete_coverage_and_tamper(self):
        g=CyclotomicGroup(20)
        model=tuple(sorted((g.labels[1],g.labels[3],g.labels[-1])))
        witnesses={}
        for p in primes(500):
            if p%20 in g.units:witnesses.setdefault(p%20,p)
        obs={p:g.galois_local(model,p)[0]for p in witnesses.values()}
        self.assertEqual(g.inverse(obs,3),model)
        bad=dict(obs);p=next(iter(bad));v=list(bad[p]);v[2]=g.ring.add(v[2],g.ring.one);bad[p]=tuple(v)
        with self.assertRaises(ValueError):g.inverse(bad,3)
        del obs[p]
        with self.assertRaises(ValueError):g.inverse(obs,3)
    def test_ramified_tensor_information_loss(self):
        g=CyclotomicGroup(9);k=next(k for k in g.labels if g.hecke_local_exp(k,3)is None)
        d=tuple((-a)%o for a,o in zip(k,g.orders,strict=True))
        self.assertEqual(g.galois_local([k],3)[0],(g.ring.one,))
        self.assertEqual(g.galois_local([d],3)[0],(g.ring.one,))
        t=tuple((a+b)%o for a,b,o in zip(k,d,g.orders,strict=True))
        self.assertEqual(g.galois_local([t],3)[0],(g.ring.one,g.ring.neg(g.ring.one)))
    def test_nonabelian_quartic_ambiguity(self):
        r=d4_study(primes(97));self.assertEqual(r["image_size"],8)
        self.assertGreater(r["cycle_only_ambiguous_places"],0)
        self.assertTrue(r["ramified_2_refused"])
        with self.assertRaises(ValueError):quartic_factor_degrees(2)
    def test_scope_and_invalid_primes(self):
        g=CyclotomicGroup(15)
        with self.assertRaises(ValueError):g.galois_local([g.labels[0]],4)
        self.assertEqual(monodromy_controls()["monodromy_factor_discriminations"],8)
        self.assertEqual(len(THEOREMS),5)
        for t in THEOREMS.values():self.assertTrue(t["not_proved"])
