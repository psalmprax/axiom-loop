import unittest
from admit import *
class Release(unittest.TestCase):
 def test_target_and_pareto(self):
  p,_,rows,frontier,low,strong=main();self.assertEqual(rat(p['problem']['inputs']['target_joint_upper']),Fraction(1,10**23));self.assertEqual(low['physical'],50667727);self.assertEqual(strong['physical'],54270123);self.assertEqual(len(frontier),2);self.assertTrue(all(x['scope']=='endpoint_ideal_prep_control' and x['target_met'] for x in frontier));self.assertLess(rat(strong['joint_upper']),rat(low['joint_upper']))
 def test_flag_control(self):
  a=ok('flagpack/certificate.json');self.assertLessEqual(rat(a['full_padded_upper']),Fraction(1,10**23));self.assertGreater(ok('flagpack/native-adverse-x.json')['target_errors'],0);self.assertEqual(ok('flagpack/native-controls.json')['valid_boundary_controls'],456)
 def test_ledger(self):
  r=ok('results/admission.json');self.assertEqual(r['actual_specialists'],6);self.assertEqual(r['ledger_audit']['totals']['spent'],7);self.assertEqual(r['ledger_audit']['tip'],r['ledger_tip']);self.assertFalse(r['circuit_target_met'])
 def test_no_float(self):
  for v in [1e-23,{'numerator':True,'denominator':10},None]:
   with self.assertRaises((ValueError,TypeError)):rat(v)
  self.assertFalse(metric('test','endpoint',1,Fraction(0),False,'none')['target_met'])
if __name__=='__main__':unittest.main()
