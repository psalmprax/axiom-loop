"""Public R4 rank proof mechanics, chart transport and exact gate identities."""
import unittest
from axiom_loop.nexus import geometry_r4 as geom
from axiom_loop.nexus import geometry_upgrade as r2

class R4GeometryMechanics(unittest.TestCase):
 def test_frozen_parent_and_transfer(self):
  r=geom.frozen()['rows'];self.assertEqual([x['resources']['cx']for x in r],[341,346])
  self.assertEqual(geom.literal_tensor(geom.transfer_terms(r[0]['payload']['terms'],r[0]['payload'],r[1]['payload'])),r[1]['payload']['source_tensor'])
 def test_local_block_exact_lower_bound(self):
  r=geom.frozen()['rows']
  a=geom.local_block_bound(r[0]['payload']['terms'][:6],3)
  b=geom.local_block_bound(r[1]['payload']['terms'][:3],2)
  self.assertEqual((a['griesmer_rank_lower_bound'],b['griesmer_rank_lower_bound']),(6,3))
  self.assertEqual(a['slice_ranks'],[3]*7);self.assertEqual(b['slice_ranks'],[2]*3)
 def test_fixed_span_extra_points_and_bound(self):
  r=geom.frozen()['rows'][0]['payload']['terms']
  b=geom.rank1_span(r,(0,1,2))
  self.assertEqual((b['rank_one_points'],b['minimum_rank_within_fixed_pair_span'],b['exact_block_subset_checks']),(49,42,896))
  self.assertEqual(len(b['extra_points']),7)
 def test_native_conjugation_exact(self):
  g=[['CX',0,1],['CX',3,4],['CX',1,2],['CX',0,1]]
  v=list(geom.rebase_conjugation_once(g));self.assertEqual(len(v),2)
  for s in v:self.assertEqual(r2.symbolic(g),r2.symbolic(s));self.assertEqual(len(s),3)
  self.assertEqual(list(geom.rebase_conjugation_once([['CX',0,1],['CX',1,0],['CX',0,1]])),[])
