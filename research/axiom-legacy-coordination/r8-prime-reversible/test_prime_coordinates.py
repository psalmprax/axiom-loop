import unittest
import prime_coordinates as p
from axiom_loop.quantum import symbolic_reversible_designer as r6
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis

class PrimeCoordinateTests(unittest.TestCase):
 def test_primes_and_matched_invertible_shears(self):
  self.assertEqual(p.P[:10],[2,3,5,7,11,13,17,19,23,29]);C=[1<<i for i in range(8)];piv=[0,1,2];free=[3,4,5,6,7]
  for policy in p.POLICIES[1:]:
   for candidate in (1,2,3):
    B,ops=p.perturb(C,piv,free,policy,0,candidate);self.assertEqual(len(ops),2+2*candidate);inv=r6.invert(B);self.assertTrue(all(r6.apply_linear(B,c)==1<<i for i,c in enumerate(inv)));self.assertTrue(all(B[i]&7==0 for i in free));self.assertTrue(all(B[i]>>3==0 for i in piv))
 def test_exact_costed_realization(self):
  n=8;g=[('CCX',0,1,t) for t in (3,4,5)]+[('CCX',1,2,t) for t in (4,5,6)];pol,_=r6.propagate(n,g);a=r6.vector_coefficients(pol);rows=r6.polar_rows(a,n);piv,free,K=r6.radical(rows,n,list(range(n)));C=[1<<i for i in range(n)]
  for j,k in zip(free,K):C[j]=k
  for policy in p.POLICIES[1:]:
   B,_=p.perturb(C,piv,free,policy,1,1);out,receipt=p.realization(a,n,piv,free,B,pol);self.assertTrue(verify_symbolic_reversible_synthesis(n,g,out)['coherent_unitary_equality']);self.assertGreaterEqual(len(out),receipt['prefix_gates']+receipt['suffix_gates'])
if __name__=='__main__':unittest.main()
