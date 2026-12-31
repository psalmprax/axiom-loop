import copy,gzip,json,os,unittest,hashlib
from pathlib import Path
from research.constantterm_bridge.registry import GROUPS,CHALLENGE_SHA
from research.constantterm_bridge.campaign import validate_owner,dependency_matrix
P=Path(__file__).resolve().parents[1]/'runs/constantterm-r1/headlines.json.gz'

def fixture():
    groups={}
    for name,rows in GROUPS.items():groups[name]={'passed':True,'scope':'controlled test','challenge_sha256':CHALLENGE_SHA,'theorems':{'Results.'+k:{'status':'bounded_model_only','scope':'test scope','missing':'general proof absent','general_proof':False}for k in rows}}
    return groups
class CampaignTests(unittest.TestCase):
    def setUp(self):self.registry=json.loads(gzip.decompress(P.read_bytes()))
    def test_exact_disjoint_headline_assignment(self):
        x=dependency_matrix(self.registry,fixture());self.assertEqual(len(x),29);self.assertEqual(sum(r['full_general_proof']for r in x.values()),0)
        self.assertEqual(len(x['Results.riemannForMotives']['alias_dependencies']),3);self.assertFalse(x['Results.riemannForMotives']['alias_dependencies_full_general'])
    def test_refuse_wrong_owner_missing_and_duplicate(self):
        rows=fixture();v=rows['shtuka'];v['theorems']['Results.galois_to_automorphic']=v['theorems'].pop('Results.periodRings')
        with self.assertRaises(ValueError):validate_owner('shtuka',v,self.registry)
    def test_external_proof_does_not_promote(self):
        v=fixture()['analytic'];v['theorems']['Results.grandRiemann']['full_general_proof']=True
        with self.assertRaises(ValueError):validate_owner('analytic',v,self.registry)
        v=fixture()['analytic'];v['challenge_sha256']='0'*64
        with self.assertRaises(ValueError):validate_owner('analytic',v,self.registry)
        v=fixture()['analytic'];v['theorems']['Results.grandRiemann']['statement_sha256']='0'*64
        with self.assertRaises(ValueError):validate_owner('analytic',v,self.registry)
    @unittest.skipUnless(os.environ.get('CONSTANTTERM_CAMPAIGN_OUTPUT'),'actual six-track output not supplied')
    def test_all_actual_receipts_and_no_general_promotion(self):
        from axiom_loop.nexus.admission_r6 import verify
        p=Path(os.environ['CONSTANTTERM_CAMPAIGN_OUTPUT']);r=json.loads((p/'report.json').read_bytes());c=json.loads((p/'evidence-index-commitment.json').read_bytes());proof=json.loads((p/'combined-multiproof.json').read_bytes());self.assertTrue(verify(proof,c,[r['combined_evidence_id']])['targets'][r['combined_evidence_id']]);self.assertEqual(r['bounded_implemented'],29);self.assertEqual(r['full_general_proofs'],0);self.assertEqual(r['owner_tracks'],6)
        groups={name:json.loads((p/(name+'-receipt.json')).read_bytes())['result']for name in GROUPS};self.assertEqual(dependency_matrix(self.registry,groups),r['matrix'])
