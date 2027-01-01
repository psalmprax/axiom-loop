import copy,unittest
from unittest.mock import patch
from parallel_pass import *
class Tests(unittest.TestCase):
 def setUp(self):
  self.c=dict(version='qos.circuit.v1',qubits=8,gates=[['CX',0,1],['CCX',4,5,6],['CX',0,2],['CX',0,1],['CCX',4,5,6],['H',1],['CX',0,1],['CX',0,1],['T',5],['CCX',4,5,6]],measure=[7,0,1])
 def test_dirty_and_barriers(self):
  a=run(self.c,1);b=run(self.c,4)
  self.assertEqual(a['circuit'],b['circuit']);self.assertEqual(a['circuit']['measure'],[7,0,1])
  self.assertEqual(a['circuit']['gates'],[['CX',0,2],['H',1],['T',5],['CCX',4,5,6]])
  self.assertEqual(a['receipt']['opaque_barriers'],2);self.assertEqual(a['receipt']['changed_owners'],3);self.assertTrue(a['receipt']['independent_global_proof']['passed'])
 def test_duplicate_missing(self):
  p=partition(self.c);r=[local_candidate(x)for x in p['jobs']]
  for bad in [r[:-1],r[:-1]+[r[0]]]:
   with self.assertRaises(Refusal):verify_merge(self.c,p,bad)
 def test_ownership_or_barrier_violation(self):
  p=partition(self.c);r=[local_candidate(x)for x in p['jobs']]
  for gate in [['CX',0,7],['H',0]]:
   q=copy.deepcopy(r);q[0]['gates']=[gate]
   with self.assertRaises(Refusal):verify_merge(self.c,p,q)
  q=copy.deepcopy(p);q['jobs'][0]['indices'].append(q['jobs'][1]['indices'][0])
  with self.assertRaises(Refusal):verify_merge(self.c,q,r)
  q=copy.deepcopy(p);q['jobs'][0]['owner']=False
  with self.assertRaises(Refusal):verify_merge(self.c,q,r)
  q=copy.deepcopy(p);q['barriers'][0]['gate']=['T',1]
  with self.assertRaises(Refusal):verify_merge(self.c,q,r)
 def test_stale_or_unsafe_or_regressed(self):
  p=partition(self.c);r=[local_candidate(x)for x in p['jobs']]
  q=copy.deepcopy(r);q[0]['policy']='fake policy'
  with self.assertRaises(Refusal):verify_merge(self.c,p,q)
  q=copy.deepcopy(r);q[0]['source_sha256']='0'*64
  with self.assertRaises(Refusal):verify_merge(self.c,p,q)
  q=copy.deepcopy(r);q[0]['gates']=[]
  with self.assertRaises(ValueError):verify_merge(self.c,p,q) # drops owed nonzero CX
  q=copy.deepcopy(r);q[0]['gates']=p['jobs'][0]['gates']+[['CX',0,1],['CX',0,1]]
  with self.assertRaises(Refusal):verify_merge(self.c,p,q)
 def test_worker_failure_atomic(self):
  before=copy.deepcopy(self.c)
  with patch('parallel_pass._batch',side_effect=RuntimeError('worker deliberate failure')):
   with self.assertRaisesRegex(Refusal,'worker failed'):run(self.c,1)
  self.assertEqual(before,self.c)
 def test_exact_identity(self):
  c=dict(version='qos.circuit.v1',qubits=4,gates=[['CCX',0,1,2],['H',3],['CCX',0,1,2]],measure=[0,3])
  self.assertEqual(run(c)['circuit'],c)
 def test_commutation_signed_dirty(self):
  # All possible 3-wire XOR target gates, every pair identified as commuting
  # must agree under exact independent dirty ANF.
  import itertools
  g=[['X',i]for i in range(3)]+[['CX',i,j]for i,j in itertools.permutations(range(3),2)]+[['CCX',i,j,k]for i,j,k in itertools.permutations(range(3),3)]
  checks=0
  for a,b in itertools.product(g,repeat=2):
   if commute(a,b):verify(ir(3,[a,b]),ir(3,[b,a]));checks+=1
  self.assertGreater(checks,50)
if __name__=='__main__':unittest.main()
