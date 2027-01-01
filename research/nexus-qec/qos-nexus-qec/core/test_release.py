import json,unittest
from fractions import Fraction
from campaign import D,sha,c
from policy import *

class Release(unittest.TestCase):
 def sample(self,**changes):
  b=baseline(10000000);x=dict(scope=SAME,width=10000000,physical=b['physical'],joint_upper=str(b['joint_upper']/2),proof_verified=True,same_contract=True,label='fixture',evidence_sha256='a'*64);x.update(changes);return x
 def test_scope_and_regressions(self):
  self.assertEqual(decision(self.sample())['decision'],'promoted_scoped_memory')
  self.assertEqual(decision(self.sample(scope=IDEAL,same_contract=False))['decision'],'separate_research')
  self.assertEqual(decision(self.sample(scope=CIRCUIT,same_contract=False,joint_upper=None))['decision'],'separate_research')
  self.assertEqual(decision(self.sample(physical=baseline(10000000)['physical']+1))['decision'],'retained_incumbent')
  self.assertEqual(decision(self.sample(proof_verified=False))['decision'],'refused')
  self.assertEqual(decision(self.sample(joint_upper='1/100'))['decision'],'refused')
  self.assertEqual(decision(self.sample(scope=FIXED,same_contract=False,physical=500_000_000))['decision'],'fixed_duration_pareto_candidate')
 def test_invalid_units_and_model_coercion(self):
  for x in [self.sample(joint_upper=.001),self.sample(physical=True),self.sample(joint_upper='2'),self.sample(evidence_sha256='bad'),self.sample(scope=FIXED),self.sample(scope=IDEAL),self.sample(same_contract='yes')]:
   with self.assertRaises(Refusal):decision(x)
 def test_frozen_release(self):
  b=json.loads((D/'results/admission.json').read_text());p=json.loads((D/'campaign.json').read_text());self.assertEqual(c.content_id(p['problem']),b['problem_id']);self.assertEqual(b['ledger_audit']['tip'],b['ledger_tip']);self.assertTrue(b['ledger_audit']['ok']);self.assertEqual(b['ledger_audit']['totals']['spent'],7)
  for row in b['admissions']:self.assertEqual(row['admission'],decision(row['candidate']))
  self.assertEqual(sum(r['admission']['decision']=='promoted_scoped_memory' for r in b['admissions']),2)
  self.assertEqual(b['analytical_fault_subsets_per_basis'],2**58)
  self.assertEqual(b['actual_specialists'],6)
  self.assertTrue(all(r['candidate']['scope']==SAME for r in b['admissions'] if r['admission']['decision']=='promoted_scoped_memory'))
 def test_independent_release_artifacts(self):
  for a,b,key in [('audit/sequence-independent.json','bound/unique-combined-receipt.json','producer_receipt_sha256'),('audit/rate-independent.json','rate-bound/output/rate-bound-receipt.json','producer_receipt_sha256'),('audit/geometry-independent.json','geometry/matrices.json','geometry_matrix_raw_sha256')]:
   row=json.loads((D/a).read_text());self.assertTrue(row['passed']);self.assertEqual(row[key],sha(D/b))
if __name__=='__main__':unittest.main()
