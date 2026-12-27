import unittest,random
from constants_phase import *

class ConstantsPhaseTests(unittest.TestCase):
    def test_exact_valuation_bijections(self):
        for n in range(3,8):
            for p in (odd_power(n,3),odd_power(n,5),odd_power(n,7),log_chart(n)):
                self.assertEqual(sorted(p),list(range(1<<n)))
                self.assertTrue(all(valuation(x,n)==valuation(y,n) for x,y in enumerate(p)))
    def test_reversible_permutation_clean_ancillas(self):
        n=5;r=random.Random(44);p=list(range(1<<n));r.shuffle(p)
        g=permutation_circuit(n,p)
        for x,y in enumerate(p):
            self.assertEqual(evaluate(g,x),(y,0))
            self.assertEqual(evaluate(g[::-1],y),(x,0))
    def test_arbitrary_phase_clean_ancillas(self):
        n=6;r=random.Random(44);table=[r.randrange(8) for _ in range(1<<n)]
        p=_monomials(n,table) if '_monomials' in globals() else __import__('scientia_x.quantum_phase_synthesis',fromlist=['_monomials'])._monomials(n,table)
        g=emit_arbitrary(n,p)
        for x,v in enumerate(table):self.assertEqual(evaluate(g,x,p.get(0,0)),(x,v))
    def test_prefix_mapping_real_cost(self):
        n=8;rows=triangular(n,'mersenne');g=linear_map_circuit(rows)
        self.assertEqual(len(g),n-1)
        for x,y in enumerate(linear_perm(rows)):self.assertEqual(evaluate(g,x),(y,0))

if __name__=='__main__':unittest.main()
