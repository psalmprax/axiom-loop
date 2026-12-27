import unittest
from photon import *
from fractions import Fraction


class TestPhoton(unittest.TestCase):
    def check_reference(self, a, inp):
        f = Factorized(a,inp)
        total=0
        for q in compositions(sum(inp),len(inp)):
            p=f.probability(q)
            self.assertAlmostEqual(p,direct_probability(a,inp,q),places=11)
            total+=p
        self.assertAlmostEqual(total,1,places=11)
        return f

    def test_bunching(self):
        f=self.check_reference(hadamard_pairs(1),(1,1))
        self.assertEqual(f.probability((1,1)),0)
        self.assertAlmostEqual(f.probability((2,0)),.5)

    def test_complex_phase(self):
        w=np.exp(2j*np.pi/3)
        a=tuple(tuple(w**(i*j) for j in range(3)) for i in range(3))
        self.check_reference(a,(1,1,1))

    def test_repeated_block(self):
        f=self.check_reference(hadamard_pairs(2),(1,1,2,0))
        self.assertEqual(f.support_size,6)
        self.assertEqual(f.stored_coefficients,5)
        self.assertEqual(f.coefficient((2,0,2,0)),1)

    def test_permuted_output_blocks(self):
        a=hadamard_pairs(2)
        a=tuple(a[i] for i in (0,2,1,3))
        f=self.check_reference(a,(1,1,1,1))
        self.assertEqual(f.support_size,4)
        self.assertEqual(f.stored_coefficients,2)

    def test_vacuum(self):
        f=self.check_reference(hadamard_pairs(3),(0,)*6)
        self.assertEqual(f.coefficient((0,)*6),1)

    def test_nonunitary(self):
        with self.assertRaises(ValueError):
            Factorized(((1,1),(0,1)),(1,1))

    def test_exact_orthogonality(self):
        with self.assertRaises(ValueError):
            Factorized(((10**16,1),(0,10**16)),(1,1))

    def test_exact_mass_mixed_cache(self):
        f=Factorized(hadamard_pairs(4),(2,0,1,1,1,1,0,0))
        self.assertEqual(f.exact_mass(),Fraction(1))
        self.assertEqual(f.exact_probability((2,0,2,0,2,0,0,0)),Fraction(1,16))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            Factorized(hadamard_pairs(1),(-1,1))
        with self.assertRaises(ValueError):
            Factorized(hadamard_pairs(1),(1,1)).coefficient((1.0,1))

    def test_exact_larger(self):
        f=Factorized(hadamard_pairs(16),(1,1)*16)
        self.assertEqual(f.support_size,2**16)
        self.assertEqual(f.stored_coefficients,2)
        self.assertEqual(f.coefficient((0,2)*16),1)
        self.assertEqual(f.coefficient((2,0)*15+(1,1)),0)
        self.assertAlmostEqual(f.probability((2,0)*16),2**-16)

    def test_no_threshold(self):
        t=1e-11
        a=((1.,-t),(t,1.))
        f=Factorized(a,(1,0))
        self.assertEqual(len(f.blocks),1)
        self.assertGreater(f.probability((0,1)),0)


if __name__=="__main__":
    unittest.main()
