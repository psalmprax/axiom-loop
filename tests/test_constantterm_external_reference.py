import json,os,unittest
from pathlib import Path
from research.constantterm_bridge.external_reference import audit
BASE=Path(__file__).resolve().parents[1]
class ExternalReferenceTests(unittest.TestCase):
    def test_published_direct_wrapper_inventory_is_not_proof(self):
        x=json.loads((BASE/'runs/constantterm-r1/external-wrapper-audit.json').read_bytes());self.assertEqual(x['headline_wrapper_count'],29);self.assertEqual(x['locally_checked_full_lean_proofs'],0);self.assertEqual(x['classical_semantic_equivalence_verified'],0)
        self.assertTrue(all(y['statement_text_identical'] and y['no_direct_sorry_marker']for y in x['rows']))
        self.assertEqual(len({y['name']for y in x['rows']}),29)
    @unittest.skipUnless(os.environ.get('CONSTANTTERM_CHALLENGE'),'actual pinned source not supplied')
    def test_exact_live_pinned_wrapper_bytes(self):
        x=audit(Path(os.environ['CONSTANTTERM_CHALLENGE']).parent);self.assertEqual(x,json.loads((BASE/'runs/constantterm-r1/external-wrapper-audit.json').read_bytes()))
