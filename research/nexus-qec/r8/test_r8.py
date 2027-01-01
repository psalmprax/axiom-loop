import json
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest

from certificate import verify_vector,solve,run,ROOT,load_quotient,verify_projection
from compact import optimized_compact
from ladder import Upper,geometry,evaluate,source_inner,arbitrary,verified_r8_inner
from aggregate import union
from replay import verify as replay
from schedule import optimized_circuit


class R8(unittest.TestCase):
    def test_exact_profiles_and_adversarial(self):
        # A chain with a loop upper row. Terminal has no outgoing arcs.
        # Equation V0=.2*V1; V1=.4*V1+.3*V2; V2=1.
        rows=[(0,100000000,1,(((1,200000000),),)),
              (0,0,1,(((1,400000000),(2,300000000)),)),
              (1,0,1,((),))]
        upper,v,scale,_=solve(rows,3)
        exact=Fraction(1,100) # .1*.2*.3/(1-.4)
        self.assertGreaterEqual(upper,exact)
        self.assertLess(upper,exact*Fraction(101,100))
        self.assertEqual(verify_vector(rows,v,scale),upper)
        with self.assertRaises(ValueError):verify_vector(rows,[0,*v[1:]],scale)
        with self.assertRaises(ValueError):verify_vector(rows,v[:-1],scale)

    def test_projection_and_compact(self):
        for d in (3,5,13):
            for b in "xz":
                compact,counts=optimized_compact(b,d)
                full,expect=optimized_circuit(b,d)
                self.assertEqual(compact.flattened(),full)
                self.assertEqual(counts,expect)
        # Native C++ enumeration compared against independent Python
        # and a fresh exact proof on actual circuits in both bases.
        with tempfile.TemporaryDirectory() as work:
            for b in "xz":
                a=run(b,5,Path(work)/b,compare=True)
                self.assertGreaterEqual(a["shortest_path"],5)
                self.assertTrue(a["source_reference_checked"])

    def test_decimal_outward_and_unbounded_ladder(self):
        p=Upper.from_fraction(Fraction(1234,10**12))
        n,t=31,2
        q=p.power_subset(n,t)
        exact=Fraction(p.m,10**p.e)**3*4495
        self.assertGreaterEqual(Fraction(q.m,10**q.e),exact)
        c=geometry(9,15)
        self.assertEqual(c["k"],241)
        self.assertEqual(c["distance_lower"],31)
        self.assertIsNone(geometry(3,2))
        a=arbitrary(10**12)
        q=a["joint_probability_upper"]
        self.assertTrue(Upper(q["mantissa"],q["decimal_exponent"]).le_power(10**12+2))

    def test_independently_admitted_r8_sources(self):
        rows=verified_r8_inner()
        for d in (151,201,251):
            matches=[r for r in rows if r[0]==d]
            self.assertEqual(len(matches),1)
            self.assertEqual(matches[0][1],2*d*d-1)
            self.assertEqual(set(matches[0][3]),{"x","z"})
        self.assertTrue(rows[-1][2].le_power(80))

    def test_axes_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)
            a={"distance":3,"physical_qubits":17,"shortest_path":3,"row_norm":840114373,
               "basis":"x","classes":4,"edges":5,"per_memory_upper":"1/100000000",
               "union_10M":"1/10"}
            for k in ("circuit_sha256","projection_sha256","weights_sha256","quotient_sha256","vector_sha256"):a[k]="0"*64
            (p/"x").write_text(json.dumps(a))
            with self.assertRaises(ValueError):union([p/"x",p/"x"])
            a["basis"]="z";a["union_10M"]="1/11"
            (p/"z").write_text(json.dumps(a))
            with self.assertRaises(ValueError):union([p/"x",p/"z"])


if __name__=="__main__":
    unittest.main()
