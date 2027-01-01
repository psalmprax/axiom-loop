"""Public R3 geometry mechanics and artifact validation."""
from pathlib import Path
import json,os,unittest
from axiom_loop.nexus import geometry_r3 as geom
from axiom_loop.nexus import geometry_upgrade as r2

class GeometryMechanics(unittest.TestCase):
    def test_pinned_r2_fixture_and_seed(self):
        f=geom.fixture()
        self.assertEqual(len(f['rows']),2)
        for row in f['rows']:
            self.assertEqual(len(geom.seed_plan(row).splitlines()),5)
            self.assertEqual(r2.resources(row['payload']['gates']),row['r2_resources'])
            self.assertEqual(r2.symbolic(row['payload']['gates']),r2.expected_anf(row['payload']['source_tensor']))
    def test_commutation_controls(self):
        self.assertTrue(geom.commute(['CX',0,2],['CX',1,2]))
        self.assertFalse(geom.commute(['CX',0,2],['CX',2,3]))
        self.assertTrue(geom.commute(['CCX',0,1,2],['CX',3,2]))
        self.assertFalse(geom.commute(['CCX',0,1,2],['CX',3,1]))
    def test_commuting_cancel_and_schedule(self):
        original=[['CX',0,2],['CX',1,2],['CX',0,2],['CCX',0,3,4],['CX',3,5]]
        new,info=geom.commute_schedule(original,713,trials=8)
        self.assertEqual(info['commuting_cx_removed'],2)
        self.assertEqual(r2.symbolic(original),r2.symbolic(new))
        self.assertLessEqual(r2.resources(new)['wire_dependency_depth'],r2.resources(original)['wire_dependency_depth'])
    def test_baseline_digest(self):
        self.assertEqual(geom.fixture()['r2_study_sha256'],'3dda11180f00e3cb98a1772221a5c42a2a506da6f42a85bbce61ff6b3a27758e')
