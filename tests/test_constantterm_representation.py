"""Scoped representation mechanics and exact stage bridge regressions."""
import os,unittest
from pathlib import Path
from research.constantterm_bridge import representation as r
from research.constantterm_bridge.representation_finite import wreath_lgroup,run_finite,run_stage_branching
from research.constantterm_bridge.representation_arthur import chevallley_check,arthur_candidate,verify_arthur,steinberg_gl2,steinberg_gl3_f2
class ConstantTermRepresentationTests(unittest.TestCase):
 def test_semidirect_block_and_asai(self):
  z=wreath_lgroup(2);self.assertEqual(z['group_order'],18);self.assertEqual(z['exact_group_laws'],972)
 def test_nonabelian_finite_induction(self):
  z=run_finite();self.assertTrue(z['passed']);self.assertEqual(sum(q['ramified_factor_checks']for q in z['cases']),128)
  self.assertEqual(z['induction_transitivity_intertwiner_checks'],24);self.assertEqual(sorted(z['clifford_projector_ranks']),[0,1,1,1])
 def test_actual_stage_wd_branching(self):
  z=run_stage_branching(Path(__file__).resolve().parents[1]);self.assertEqual(z['cases'],72);self.assertEqual(z['local_factor_branching_checks'],72);self.assertEqual(z['malformed_wd_rejected'],4)
 def test_chevalley_arthur(self):
  c=chevallley_check(3,2);self.assertEqual(c['split_weight_smith'],[1,1,1]);self.assertEqual(c['chevalley_weight_smith'],[1,1])
  a=arthur_candidate((1,2,3),5,0);self.assertEqual(verify_arthur(a)['central_weight_sum'],0)
  a['simple_spectrum'][0][1]+=1
  with self.assertRaises(AssertionError):verify_arthur(a)
 def test_finite_generic_regular(self):
  for z in (steinberg_gl2(3),steinberg_gl3_f2()):
   self.assertEqual(z['irreducible_character_norm'],1);self.assertEqual(z['borel_fixed_dimension'],1);self.assertEqual(z['whittaker_generic_dimension'],1);self.assertTrue(z['gram_operator_exact'])
 @unittest.skipUnless(os.environ.get('CONSTANTTERM_CHALLENGE'),'external pinned source not supplied')
 def test_actual_headline_declarations(self):
  z=r.declarations(os.environ['CONSTANTTERM_CHALLENGE']);self.assertEqual(set(z),{'Results.'+x for x in r.NAMES});self.assertTrue(all(v['source_has_sorry']for v in z.values()))
