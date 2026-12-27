import unittest,random
from prime_phase import *
from large_phase import chart,solve

class PrimeCoordinateTests(unittest.TestCase):
    def test_bijections_and_exact_linear(self):
        for n in range(3,9):
            N=1<<n
            for kind,rep,p in maps(n):
                self.assertEqual(sorted(p),list(range(N)))
                q=transform(n,[3+4*(x&7==7) for x in range(N)],p)
                self.assertEqual(q['basis_checks'],N)
                if kind in ('identity','gray','prime_bitmask_basis','random_equal_step_linear','random_weight_matched_linear'):
                    self.assertTrue(q['weighted_admissible'])
                    self.assertIn('native_cost',q)
    def test_large_triangular_inverse(self):
        for n in (32,64,128):
            rows=chart(n,'prime_triangular',random.Random(1));r=random.Random(n)
            for _ in range(30):
                m=r.getrandbits(n);v=solve(rows,m);out=0
                for j in range(n):
                    if v>>j&1:out^=rows[j]
                self.assertEqual(m,out)
    def test_nonlinear_mapping_not_free(self):
        n=6;p=next(p for kind,rep,p in maps(n) if kind=='prime_residue_rank')
        row=transform(n,[x%8 for x in range(1<<n)],p)
        self.assertNotIn('native_cost',row)
        self.assertGreater(row['permutation_transposition_lower_bound'],0)

if __name__=='__main__':unittest.main()
