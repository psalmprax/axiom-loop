import unittest, math
from transversal import *
import transversal
from detector import certify,error_masks
from batch_detector import schedule,report
from streamed import axis_cover,resource_prepare,injection_phase,final_data
from independent_stream import forward
class R15(unittest.TestCase):
 def test_original_mod8_witnesses(self):
  r=json.loads((HERE/'transversal-receipt.json').read_text());sx,lx,T=transversal.load();A,E=transversal.matrix(sx,lx)
  terms=[[(v['logical_mask'],v['exponent'])] for v in r['actual_78_targets']]+[T]+[[(v['logical_mask'],v['exponent'])] for v in r['all_exponents_infeasible_witnesses']]
  ws=[v['witness'] for v in r['actual_78_targets']]+[r['whole_layer']['witness']]+r['all_exponents_infeasible_witnesses'];B=transversal.rhs(E,terms,len(sx))
  for j,w in enumerate(ws):
   d=w['divisor'];a=np.zeros(64,dtype=np.int64);b=0
   for i,c in w['row_combo']:a+=c*A[i];b+=c*int(B[i,j])
   self.assertTrue(np.all(a%d==0));self.assertNotEqual(b%d,0)
  self.assertEqual(len(r['all_exponents_feasible']),78)
  self.assertTrue(all(v['exponent']==4 for v in r['all_exponents_feasible']))
  for v in r['all_exponents_feasible']:
   b=transversal.rhs(E,[[(v['logical_mask'],v['exponent'])]],len(sx))[:,0]
   self.assertTrue(np.all((A.astype(np.int64)@np.array(v['solution'])-b)%8==0))
 def test_kernel_only_logical_pauli(self):
  from protected_injection import rref
  r=json.loads((HERE/'transversal-receipt.json').read_text());g=r['kernel_generators']
  self.assertEqual(len(g),44);self.assertEqual(int(r['kernel_solver']['solution_count_homogeneous']),2**44)
  self.assertEqual(len(rref([sum(bool(v)<<i for i,v in enumerate(x['physical_exponents'])) for x in g])[0]),44)
  for v in g:self.assertTrue(all(m.bit_count()==1 and a==4 for m,a in v['logical_polynomial']))
  self.assertEqual(len(rref([sum(m for m,a in v['logical_polynomial']) for v in g])[0]),12)
 def test_all_lowweight_detector_supports(self):
  r=json.loads((HERE/'detector-receipt.json').read_text());sx,sz,_=frozen_data()
  for a,rows in [('X',sx),('Z',sz)]:self.assertEqual(certify(rows,r['axes'][a]['selected_masks']),43744)
 def test_actual_batched_detector(self):
  r=json.loads((HERE/'batched-detector-receipt.json').read_text())
  B=schedule(r['selected_masks_X'],r['selected_masks_Z'],r['group_size'],r['group_order']);v=report(B)
  self.assertEqual(v['locations'],r['selected']['locations']);self.assertEqual(v['outcomes'],r['selected']['outcomes']);self.assertEqual(v['accepted_uncontained'],0)
 def test_asymmetric_negative_control(self):
  from protected_injection import code
  dc,ac=axis_cover();_,_,T=frozen_data();rx,rz,lx,lz=code();m=T[0]['mask'];J=('Z',m|(lz<<64),'J')
  # X fault on the resource parity support gives identical wrong m; Z
  # cover catches it. A Z fault commutes with joint and is Hamming-correctable.
  q=64+next(bits(lz));x,z,f,a=forward(J,79,1<<q,0);x,z,f,b=forward(J,79,x,z);self.assertEqual((a,b),(1,1))
  self.assertTrue(any(forward(('Z',v<<64,'S'),79,x,z)[3] for v in ac))
  x,z,f,a=forward(J,79,0,1<<q);self.assertEqual(a,0)
  self.assertFalse(any(forward(('Z',v<<64,'S'),79,x,z)[3] for v in ac))
  # Data X persists through diagonal joint measurements and is caught by
  # final shared data Z cover; data Z is an allowed one-site residual.
  q=next(bits(m));x,z,f,a=forward(J,79,1<<q,0);self.assertEqual(a,1)
  self.assertTrue(any(forward(('Z',v,'S'),64,x&((1<<64)-1),z&((1<<64)-1))[3] for v in dc))
 def test_streamed_worst_path(self):
  r=json.loads((HERE/'streamed-receipt.json').read_text());v=min(r['arms'],key=lambda x:x['worst_locations'])
  self.assertEqual(v['batch_size'],4);self.assertEqual(v['worst_branches'],sum(v['outcomes'].values()));self.assertEqual(v['accepted_uncontained'],0)
  self.assertLess(v['worst_locations'],r['reference_worst_locations']/2)
if __name__=='__main__':unittest.main()
