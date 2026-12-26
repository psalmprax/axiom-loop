"""Cross-repository exact regression tests on the pinned actual DQI tensor."""
import json,random,unittest
from pathlib import Path
from axiom_gtc.omega_actual_tower import recover_terms
from axiom_gtc.omega_trace_projection import (projection,rebase,compile_accumulator,
    scalar_phase,compile_phase,compile_measurement_uncompute)
from scientia_x.omega_field_isotopy import discover
from scientia_x.omega_trace_discovery import discover_projection
from apedp_dyn.omega_field_isotopy_certificate import verify
from apedp_dyn.omega_trace_certificate import verify_projection,verify_compiled,verify_measurement_uncompute,verify_collision
from omega.omega_projection_probe import find_collision
T=json.loads((Path(__file__).resolve().parents[1]/"docs/evidence/omega-r6-actual-tensor.json").read_text())["tensor"]
C=discover(T)
class TraceProjectionTest(unittest.TestCase):
    def test_isotopy(self): self.assertEqual(verify(T,C)["basis_pairs"],576)
    def test_degrees(self):
        for k,r in [(1,24),(2,36),(3,48),(4,54),(6,60),(8,81),(12,84)]:
            p,c=projection(C,k,7)
            self.assertEqual(verify_projection(T,p,c)["ccx"],r)
            self.assertEqual(verify_compiled(T,p,compile_accumulator(24,k,c))["counts"]["CCX"],r)
    def test_weighted_recognition(self):
        for k in (1,2,3,4,6,8,12):
            p,c=projection(C,k,41)
            d=discover_projection(C,p)
            self.assertEqual(d["subfield_degree"],k)
            q,t=projection(C,k,d["beta"])
            self.assertEqual(verify_projection(T,p,rebase(q,t,p))["ccx"],len(c))
    def test_rebased_rows(self):
        p,c=projection(C,12)
        q=list(p);q[0]^=q[1];q[4],q[9]=q[9],q[4]
        self.assertEqual(verify_projection(T,q,rebase(p,c,q))["projection_rank"],12)
    def test_incompatible_rows(self):
        p,c=projection(C,12)
        with self.assertRaises(ValueError):rebase(p,c,[p[0]]*12)
        rng=random.Random(12)
        self.assertTrue(any(discover_projection(C,[rng.randrange(1,1<<24) for _ in range(12)]) is None for _ in range(3)))
    def test_mutated_term(self):
        p,c=projection(C,12)
        bad=list(c);bad[0]=(bad[0][0]^1,bad[0][1],bad[0][2])
        with self.assertRaises(ValueError):verify_projection(T,p,bad)
    def test_phase(self):
        p,l=scalar_phase(C,11)
        g=compile_phase(24,l)
        d=verify_compiled(T,[p],g,phase=True)
        self.assertEqual((d["counts"]["CCX"],d["counts"]["CZ"],d["width"]),(0,24,48))
        with self.assertRaises(ValueError):verify_compiled(T,[p],[x for i,x in enumerate(g) if i!=next(j for j,v in enumerate(g) if v[0]=="CZ")],phase=True)
    def test_measurement_cleanup(self):
        p,c=projection(C,12)
        g=compile_measurement_uncompute(24,12,c)
        self.assertEqual(verify_measurement_uncompute(T,p,g)["ccx"],0)
        self.assertEqual(verify_measurement_uncompute(T,p,g)["symbolic_measurement_bits"],12)
        i=next(i for i,x in enumerate(g) if x[0]=="IF_CZ")
        with self.assertRaises(ValueError):verify_measurement_uncompute(T,p,g[:i]+g[i+1:])
    def test_full_measurement_cleanup(self):
        p=[1<<i for i in range(24)]
        self.assertEqual(verify_measurement_uncompute(T,p,compile_measurement_uncompute(24,24,recover_terms(C)))["ccx"],0)
    def test_counterexample_probe(self):
        p,c=projection(C,12,7);r=find_collision(T,p)
        self.assertEqual(verify_collision(T,p,r)["cost"],2)
        self.assertTrue(all(not z or any((row&z).bit_count()&1 for row in p) for line in T for z in line))
    def test_wrong_width_and_phase_rejected(self):
        p,c=projection(C,12);g=compile_accumulator(24,12,c)
        with self.assertRaises(ValueError):verify_compiled(T,p,g+(("CX",0,60),))
        with self.assertRaises(ValueError):verify_compiled(T,p,g+(("CZ",0,24),))
if __name__=="__main__":unittest.main()
