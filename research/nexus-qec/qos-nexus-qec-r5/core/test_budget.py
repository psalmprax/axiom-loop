import unittest,copy
from fractions import Fraction
from budget import *
class BudgetTest(unittest.TestCase):
 def setUp(self):self.r=mint_prior(D.parent/'qos-nexus-qec-r4');self.j=job('a','x','x13',parallel=10,rounds=13)
 def test_exact_sum(self):
  v=evaluate([self.j],self.r);self.assertEqual(Fraction(v['uncapped_union_upper']),10*Fraction(self.r['x13']['risk_upper']));self.assertEqual(v['peak_modeled_physical_qubits'],3370)
 def test_parallel_vs_serial(self):
  b=job('b','z','z13',parallel=10,phase='a',repetitions=2);v=evaluate([self.j,b],self.r);self.assertEqual(v['peak_modeled_physical_qubits'],6740);self.assertEqual(v['modeled_qubit_rounds'],30*337*13)
  b['phase']='b';self.assertEqual(evaluate([self.j,b],self.r)['peak_modeled_physical_qubits'],3370)
 def test_bad_jobs(self):
  for k,v in [('mode','live_quantum_memory'),('mode','logical_gate'),('basis','z'),('rounds',31),('noise','correlated_temporal'),('repetitions',True),('parallel',0),('certificate','none')]:
   with self.subTest(k=k,v=v):
    z=dict(self.j);z[k]=v
    with self.assertRaises(ValueError):evaluate([z],self.r)
 def test_sample_refused(self):
  self.r['x13']['evidence_kind']='observed_zero_failures'
  with self.assertRaises(ValueError):evaluate([self.j],self.r)
 def test_exact_target(self):
  self.r['x13']['risk_upper']='1/1000000000000000000000000';self.assertTrue(evaluate([self.j],self.r)['target_met']);self.j['parallel']+=1;self.assertFalse(evaluate([self.j],self.r)['target_met'])
 def test_wrong_z31(self):
  with self.assertRaises(ValueError):evaluate([job('missing','z','x31',rounds=31)],self.r)
 def test_duplicate(self):
  with self.assertRaises(ValueError):evaluate([self.j,self.j],self.r)
if __name__=='__main__':unittest.main()
