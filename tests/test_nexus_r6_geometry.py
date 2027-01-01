"""Public R6 exact marker-order and baseline mechanics."""
import unittest
from axiom_loop.nexus import geometry_r6 as g
from axiom_loop.nexus import geometry_r5 as r5
from axiom_loop.nexus import geometry_upgrade as r2

class R6GeometryMechanics(unittest.TestCase):
 def test_frozen_parent_and_roundtrip(self):
  f=g.frozen()
  self.assertEqual([x['resources']['cx']for x in f['rows']],[324,332])
  for row in f['rows']:
   p=row['payload'];b=r5.split_banks(p['gates']);native,order=g.join_reordered(b)
   self.assertEqual(order,list(range(42)))
   self.assertEqual(r2.symbolic(native),r2.expected_anf(p['source_tensor']))
 def test_marker_equivalence_ignores_only_order(self):
  a=[[1,0,0],[1,1,1]]
  self.assertTrue(g.marker_equivalence(a,[[1,1,1],[1,0,0]]))
  self.assertFalse(g.marker_equivalence(a,[[1,1,0],[1,0,1]]))
 def test_marker_endpoint_required(self):
  a=[[0,0,1],[1,0,1],[0,0,1]]
  b=[[0,1,0],[1,0,0],[0,1,0]]
  self.assertTrue(g.marker_equivalence(a,b))
  self.assertFalse(g.marker_equivalence(a,b[:-1]))
