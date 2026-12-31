"""R5 independent mechanics for quotient arithmetic and parity-bank semantics."""
import unittest
from axiom_loop.nexus import geometry_r5 as g
from axiom_loop.nexus import geometry_upgrade as r2

class R5GeometryMechanics(unittest.TestCase):
 def test_frozen_parent_and_bank_roundtrip(self):
  f=g.frozen()
  self.assertEqual([x['resources']['cx']for x in f['rows']],[329,337])
  for row in f['rows']:
   p=row['payload'];banks=g.split_banks(p['gates']);native=g.join_banks(banks)
   self.assertEqual(r2.symbolic(native),r2.expected_anf(p['source_tensor']))
   self.assertTrue(all(g.bank_signature(b)[1]==[1<<i for i in range(12)]for b in banks))
 def test_gf4_scalar_and_reduce(self):
  self.assertEqual(g.sc(2,2),3);self.assertEqual(g.sc(3,3),2)
  a=g.matrix(1,1);b=g.matrix(2,2);B=g.gf4_basis([a])
  self.assertEqual(len(B),1);self.assertEqual(g.gf4_reduce(B,b),(0,3))
  v=g.matrix(4,1);self.assertNotEqual(g.gf4_reduce(B,v)[0],0)
 def test_bank_marker_active_row_change(self):
  a=[[0,0,1],[1,0,1],[0,0,1]]
  b=[[0,1,0],[1,0,0],[0,1,0]]
  self.assertEqual(g.bank_signature(a),g.bank_signature(b))
 def test_gate_encoding(self):
  gates=[['CX',0,1],['CCX',0,12,24]]
  self.assertEqual(g.decode_gates(g.encode_gates(gates)),gates)
