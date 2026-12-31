import unittest
import stim
from toric import cells,rank,dot,check_geometry,circuit
class TestGeometry(unittest.TestCase):
 def test_geometry(self):
  for d in (4,6,8,10):
   x=check_geometry(d);self.assertEqual(x['k'],2);self.assertEqual(x['distance'],{'X':d,'Z':d});self.assertEqual(x['rank_x'],d*d//2-1)
 def test_bad_geometry(self):
  x=check_geometry(4);hx=list(x['hx']);hz=x['hz'];hx[0]^=1;self.assertTrue(any(dot(a,b)for a in hx for b in hz));self.assertRaises(AssertionError,cells,5)
 def test_schedule(self):
  for d in (4,6):
   for b in 'xz':
    c=circuit(d,b,.001,d);self.assertEqual(c.num_observables,2);self.assertEqual(len(c.get_final_qubit_coordinates()),2*d*d)
    for ins in c.flattened():
     if ins.name=='CX':
      ts=ins.targets_copy();self.assertEqual(len(ts),len(set(t.value for t in ts)))
    dem=c.detector_error_model(decompose_errors=True);self.assertEqual(len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False)),d)
 def test_bad_detector(self):
  c=circuit(4,'x',.001,4);c.append('DETECTOR',[stim.target_rec(-1)]);self.assertRaises(ValueError,c.detector_error_model)
if __name__=='__main__':unittest.main()
