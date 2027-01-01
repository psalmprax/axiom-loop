import json,unittest,itertools,tempfile
from lane_bound import *
class LaneTests(unittest.TestCase):
    def test_exact_fiber_polynomial(self):
        exp,mul,inv,power=make_field(0x211)
        xs=exp[0:14]
        R=interpolate(xs,mul,inv,power)
        self.assertEqual(len(R),14)
        solutions=[x for x in exp if mul(x,mul(evaluate(R,x,mul),evaluate(R,x,mul)))==1]
        self.assertTrue(set(xs).issubset(solutions))
        self.assertLessEqual(len(solutions),27)
    def test_count_double_count_identity(self):
        self.assertEqual(math.comb(31,15),math.comb(31,16))
        self.assertEqual(Fraction(math.comb(511,15),math.comb(511,16)),Fraction(1,31))
        self.assertEqual(Fraction(511-15,16),31)
    def test_odd_probability_small(self):
        for n in range(4,8):
            for w in range(n+1):
                for size in range(n+1):
                    hits=sum(sum(i<w for i in c)%2 for c in itertools.combinations(range(n),size))
                    theory=sum(math.comb(w,j)*math.comb(n-w,size-j) for j in range(1,size+1,2) if j<=w and size-j<=n-w)
                    self.assertEqual(hits,theory)
    def test_pinned_receipt(self):
        self.assertTrue(verify_receipt(Path(__file__).parent/'receipt.json'))
    def test_root_mutation(self):
        m=json.loads((BASE/'n511-t15-matrix.json').read_text())
        m['bch_root_exponents_covered'].remove(33)
        with self.assertRaises(ValueError):verify_model(m)
if __name__=='__main__':unittest.main()
