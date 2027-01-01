import itertools,json,unittest
from fractions import Fraction as F
from composition import categorical_tail,tail,S,D,sha
class Tests(unittest.TestCase):
 def test_exact_categorical_enumeration(self):
  for n in range(1,7):
   for u,f in [(F(1,10),F(1,5)),(F(0),F(1,3)),(F(1,4),F(0)),(F(1,2),F(1,2))]:
    masses=[1-u-f,f,u]
    for d in range(1,2*n+2):
     expected=F(0)
     for seq in itertools.product(range(3),repeat=n):
      if sum(seq)>=d:
       p=F(1)
       for w in seq:p*=masses[w]
       expected+=p
     self.assertEqual(categorical_tail(n,d,u,f),expected)
 def test_binomial_rounding_no_flag(self):
  for n in range(1,16):
   for t in range(n):
    q=F(1,100);v=categorical_tail(n,2*t+1,q,F(0))
    u=F(tail(S//100,n,t),S)
    self.assertLessEqual(v,u);self.assertLess(u-v,F(1,S))
 def test_common_mode_counterexample(self):
  # Perfectly correlated failures violate disjoint-location contract.
  p=F(1,100);ind=categorical_tail(15,3,p,F(0))
  self.assertLess(ind,p)
 def test_no_invented_flags(self):
  for u,f in [(F(-1,4),F(0)),(F(3,4),F(3,4))]:
   with self.assertRaises(AssertionError):categorical_tail(3,3,u,f)
 def test_native_pilot_pins(self):
  for b in 'xz':
   p=json.loads((D/f'pilot-{b}.json').read_text());d=json.loads((D/f'pilot-decode-{b}.json').read_text())
   self.assertEqual(p['residual_sha256'],sha(D/f'pilot-{b}-errors.bin'));self.assertEqual(d['inner_errors'],p['inner_errors'])
   self.assertEqual(d['outer_errors'],0);self.assertEqual(d['outer_logical_read'],431395);self.assertEqual(d['control_corrected_errors'],1805)
if __name__=='__main__':unittest.main()
