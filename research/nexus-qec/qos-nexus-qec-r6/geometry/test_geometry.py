import unittest,tempfile
from pathlib import Path
from lattice import Geometry,dot,rank
from adapter import evaluate,verify,baseline_config,generate,cfg
class Tests(unittest.TestCase):
 def test_exact_odd_family(self):
  for d in (3,5,7,9):
   g=Geometry(d*d+1,1,d);self.assertEqual(g.distance,[d,d]);self.assertEqual(g.rank,[(d*d-1)//2]*2);self.assertEqual(g.n,d*d+1)
 def test_invalid_inputs(self):
  for a in ((5,5,0),(6,3,2),(4,1,1),(4,0,0)):
   with self.assertRaises(ValueError):Geometry(*a)
  with self.assertRaises(ValueError):Geometry(26,1,5).circuit('x',8,(0,0,2,3))
 def test_logical_and_native(self):
  for d in (5,7):
   g=Geometry(d*d+1,1,d);self.assertTrue(all(not dot(x,z)for x in g.checks[0]for z in g.checks[1]));self.assertEqual(rank(g.checks[0]+g.logical[0]),g.rank[0]+2)
   for b in 'xz':
    c=g.circuit(b,8);self.assertEqual(c.num_observables,2);c.detector_error_model()
 def test_adapter_actual_and_negative(self):
  self.assertEqual(len(generate(0,baseline_config())),2)
  import os
  with tempfile.TemporaryDirectory() as d:
   config=dict(cfg(10,1,3),shots=32);r=evaluate(config,17,d);self.assertTrue(verify(config,17,r,d));p=Path(d)/'geometry-evidence.json';p.write_bytes(p.read_bytes()+b' ');self.assertFalse(verify(config,17,r,d))
if __name__=='__main__':unittest.main()
