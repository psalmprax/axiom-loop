import unittest
from independent_replay import *
class R14(unittest.TestCase):
 def test_rm_exact_code_and_readout(self):
  sx,sz,lx,lz=code(); self.assertEqual(len(sx),4);self.assertEqual(len(sz),10)
  # Independent exact logical distances of this small code.
  dx=min(m.bit_count() for m in range(1,1<<15) if not syndrome(m,sz) and parity(m,lz))
  dz=min(m.bit_count() for m in range(1,1<<15) if not syndrome(m,sx) and parity(m,lx))
  self.assertEqual((dx,dz),(7,3));self.assertEqual(verify_rules()['destructive_readout_checks'],32768)
 def test_encoder_forward_exhaustive(self):
  sx,sz,lx,lz=code();L=encoder(sx+[lx]);h,locs=encoding_faults(L)
  self.assertEqual(h,encoding_independent_census(L))
 def test_exact_fault_obstruction_cover(self):
  p,state,reps,L,h,locs,bad=resource_checks();self.assertEqual(len(state),15);self.assertEqual(bad,166);self.assertEqual(len(p),6)
  self.assertTrue(all(comm_report(x,z,p) or comm_report(x,z,state) in reps for x,z,k in h))
 def test_cover_every_single_site(self):
  C,detail=combined_cover();self.assertEqual(len(C),6)
  for q in range(79):
   for x,z in ((1<<q,0),(0,1<<q),(1<<q,1<<q)):self.assertTrue(comm_report(x,z,C))
 def test_real_invisible_phase_obstacle_removed_by_resource(self):
  _,_,lx,lz=code();C,_=combined_cover()
  for q in range(64,79):
   # Each exposed physical Z after transversal T is not a logical Z.
   self.assertTrue(comm_report(0,1<<q,C))
 def test_joint_repeat_without_detection_negative_control(self):
  m=frozen_data()[2][0]['mask'];_,_,lx,lz=code();J=('Z',m|(lz<<64),'J')
  q=64+next(bits(lz));x,z,flag,r0=simulate_check(1<<q,0,J);self.assertFalse(flag)
  x,z,flag,r1=simulate_check(x,z,J);self.assertFalse(flag)
  self.assertEqual((r0,r1),(1,1)) # wrong joint outcome looks consistent
  cover,_=combined_cover();actual=[]
  for C in cover:
   x,z,flag,out=simulate_check(x,z,C);self.assertFalse(flag);actual.append(out)
  self.assertIn(1,actual) # detecting pass is essential
 def test_full_single_fault_receipts(self):
  A=json.loads((HERE/'receipt.json').read_text());B=json.loads((HERE/'compact-receipt.json').read_text())
  for a,b in zip(A['arms'],B['arms']):
   self.assertEqual(a['accepted_uncontained'],0);self.assertEqual(b['accepted_uncontained'],0)
   self.assertEqual(sum(b['outcomes'].values()),b['all_single_branches'])
   self.assertLess(b['all_locations'],a['all_locations']/12)
   self.assertLess(b['conditional_two_plus_bounds']['1e-10']['accepted_wrong_given_acceptance_upper'],1e-10/3)
if __name__=='__main__':unittest.main()
