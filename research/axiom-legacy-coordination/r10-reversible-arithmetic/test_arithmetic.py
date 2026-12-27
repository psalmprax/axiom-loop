import unittest
from decimal import Decimal
from axiom_loop.quantum import symbolic_reversible_designer as r6
import position_experiment as p
import arithmetic_charts as a

class ArithmeticTests(unittest.TestCase):
 def test_position_orders_are_bijections_and_finite_precision_stable(self):
  o,g=p.orders();self.assertEqual(len(o),15)
  for v in o.values():self.assertEqual(sorted(v),list(range(1,25)))
  self.assertEqual(o['odd_first'][:12],list(range(1,25,2)));self.assertEqual(o['even_first'][:12],list(range(2,25,2)));self.assertEqual(o['prime_first'][:9],[2,3,5,7,11,13,17,19,23])
  self.assertTrue(all(Decimal(x)>Decimal('1e-65') for x in g.values()))
 def test_rank_ties_and_direction(self):
  self.assertEqual(p.tied_ranks([3,1,1,2]),[4,1.5,1.5,3]);r=p.tied_ranks(list(range(24)));self.assertEqual(r,list(range(1,25)))
 def test_direct_streams_exact_invertible(self):
  piv=[0,1,2,3];free=[4,5,6,7]
  for name in a.FAMILIES:
   v=a.seq(name,17,12);self.assertEqual(v,a.seq(name,17,12));ops=a.shears(v,piv,free);self.assertEqual(len(ops),6);C=[1<<i for i in range(8)]
   for i,j in ops:C[i]^=C[j]
   inv=r6.invert(C);self.assertTrue(all(r6.apply_linear(C,x)==1<<i for i,x in enumerate(inv)));self.assertTrue(all(C[i]&15==0 for i in free));self.assertTrue(all(C[i]>>4==0 for i in piv))
if __name__=='__main__':unittest.main()
