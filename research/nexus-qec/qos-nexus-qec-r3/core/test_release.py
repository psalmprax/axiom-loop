import unittest
from admit import *
class Release(unittest.TestCase):
 def test_target_and_pareto(self):
  p,_,rows,frontier,low,strong=main();self.assertEqual(rat(p['problem']['inputs']['target_joint_upper']),Fraction(1,10**13));self.assertEqual(low['physical'],54270123);self.assertEqual(strong['physical'],86716485);self.assertEqual(len(frontier),2);self.assertTrue(all(x['scope']=='endpoint_ideal_prep_control' and x['target_met'] for x in frontier));self.assertLess(rat(strong['joint_upper']),rat(low['joint_upper']))
 def test_no_float(self):
  for v in [1e-13,{'numerator':True,'denominator':10},None]:
   with self.assertRaises((ValueError,TypeError)):rat(v)
  self.assertFalse(metric('test','endpoint',1,Fraction(0),False,'none')['target_met'])
 def test_ledger(self):
  r=ok('results/admission.json');self.assertEqual(r['actual_specialists'],6);self.assertEqual(r['ledger_audit']['totals']['spent'],7);self.assertEqual(r['ledger_audit']['tip'],r['ledger_tip']);self.assertFalse(r['circuit_target_met'])
 def test_full_padding_and_controls(self):
  a=ok('block/certificate.json');self.assertLessEqual(rat(a['full_padded_upper']),Fraction(1,10**13));self.assertGreater(int(a['analytic_correctable_patterns']['n2047-t31']),10**12);self.assertGreater(ok('block/native-adverse-x.json')['target_errors'],0);self.assertEqual(ok('block/native-tests.json')['actual_correctable_cases'],8500)
if __name__=='__main__':unittest.main()
