import json,unittest,itertools
from bound import *
class Tests(unittest.TestCase):
    def test_exact_bound(self):
        r=compute();self.assertEqual(r,json.loads((OUT/'bound.json').read_text()));self.assertTrue(r['passed'])
    def test_cost_dp_small(self):
        for n in range(3,8):
            for t in range(1,n//2+1):
                T=F(1,5);E=F(1,20);p=(1-T,T-E,E)
                exact=sum(math.prod(p[v] for v in x) for x in itertools.product(range(3),repeat=n) if sum(x)>2*t)
                self.assertEqual(outer_tail(n,t,ceil(T),ceil(E)),ceil(exact))
    def test_weight_formula(self):
        self.assertEqual(prior_factors(511,15),15)
        self.assertEqual(prior_factors(127,6),F(57,7))
        self.assertEqual((F(2)+F(15*2,122))*F(7,121),F(959,7381))
    def test_native_receipts(self):
        for b in 'xz':
            x=json.loads((OUT/f'native-{b}.json').read_text())
            self.assertTrue(x['passed']);self.assertEqual(x['target_read'],10_000_000)
            self.assertEqual(x['data_samples'],32_160_417);self.assertEqual(x['target_errors'],0)
            self.assertGreater(x['actual_inner_reject_flags'],0)
            self.assertEqual(sum(r['flagged'] for r in x['tiles']),x['actual_inner_reject_flags'])
        c=json.loads((OUT/'native-controls.json').read_text())
        self.assertEqual(c['valid_boundary_controls'],976);self.assertEqual(c['malformed_or_overbudget_refusals'],4)
if __name__=='__main__':unittest.main()
