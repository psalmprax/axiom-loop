import unittest,json
from fractions import Fraction
from admit import *
class Release(unittest.TestCase):
 def test_exact_target(self):
  p,_,rows,frontier,low,strong=main();self.assertEqual(Fraction(p['problem']['inputs']['target_joint_upper']['numerator'],p['problem']['inputs']['target_joint_upper']['denominator']),Fraction(1,10**8))
  self.assertEqual(low['physical'],88489917);self.assertEqual(strong['physical'],367244874)
  self.assertLess(rat(low['joint_upper']),Fraction(1,10**8));self.assertLess(rat(strong['joint_upper']),rat(low['joint_upper']));self.assertEqual(len(frontier),2)
  self.assertTrue(all(r['scope']=='endpoint_ideal_prep_control' and r['proof_verified'] for r in frontier))
 def test_no_float_or_scope_coercion(self):
  for v in [1e-8,{'numerator':True,'denominator':10},None]:
   with self.assertRaises(ValueError):rat(v)
  row=metric('unverified','endpoint_ideal_prep_control',88489917,Fraction(1,10**20),False,'none');self.assertFalse(row['target_met'])
 def test_ledger_sealed(self):
  r=ok('results/admission.json');self.assertEqual(r['actual_specialists'],6);self.assertEqual(r['ledger_audit']['totals']['spent'],7);self.assertEqual(r['ledger_audit']['tip'],r['ledger_tip']);self.assertFalse(r['circuit_target_met'])
  self.assertEqual(len(r['units']),7)
 def test_native_adverse_and_padding(self):
  r=ok('extended/receipt.json');self.assertGreater(r['adverse_control']['target_errors'],0);self.assertEqual(r['native_tests']['actual_correctable_cases'],9600)
  self.assertTrue(all(x['target_errors']==0 and x['padding_errors']==0 for x in r['replays']))
  a=ok('extended/certificate.json');self.assertLessEqual(rat(a['full_padded_upper']),Fraction(1,10**8));self.assertGreater(int(a['analytic_correctable_patterns_by_component'][0]),10**12)
if __name__=='__main__':unittest.main()
