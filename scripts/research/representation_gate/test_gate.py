import copy,json,tempfile,unittest
from pathlib import Path
from representation_gate import *
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.p=self.root/'policy.json';self.m=self.root/'manifest.json'
        self.policy={'schema':SCHEMA,'scopes':{}};self.man={'schema':SCHEMA,'release':'test','policy_sha256':'','tracks':[],'promotion':dict(request_global_equivalence=False,request_complete_decoder=False,request_general_model=False)}
        for s in sorted(MANDATORY):
            f=self.root/(s+'.txt');f.write_text(s);r=dict(path=f.name,sha256=digest(f));contract=dict(field='Q',source_axes=['i','j'],target_axes=['j','i'],semantic='exact scoped',invariants=['equivariance'])
            self.policy['scopes'][s]=dict(contract=contract,admitted_verdicts=['finite_validation'],required_evidence_sha256=[r['sha256']])
            self.man['tracks'].append(dict(scope=s,contract=copy.deepcopy(contract),verdict='finite_validation',evidence=[r],limitations='bounded example'))
        self.p.write_text(json.dumps(self.policy));self.h=digest(self.p);self.man['policy_sha256']=self.h
    def tearDown(self):self.temp.cleanup()
    def runcheck(self):self.m.write_text(json.dumps(self.man));return evaluate(self.m,self.p,self.h)
    def test_baseline(self):self.assertTrue(self.runcheck()['claims_valid'])
    def test_missing(self):self.man['tracks'].pop();self.assertRaises(Refusal,self.runcheck)
    def test_duplicate(self):self.man['tracks'].append(self.man['tracks'][0]);self.assertRaises(Refusal,self.runcheck)
    def test_wrong_field(self):self.man['tracks'][0]['contract']['field']='GF2';self.assertRaises(Refusal,self.runcheck)
    def test_wrong_layout(self):self.man['tracks'][0]['contract']['source_axes'].reverse();self.assertRaises(Refusal,self.runcheck)
    def test_wrong_semantics(self):self.man['tracks'][0]['contract']['semantic']='same norms';self.assertRaises(Refusal,self.runcheck)
    def test_wrong_proof_scope(self):self.man['tracks'][0]['verdict']='exact_scope';self.assertRaises(Refusal,self.runcheck)
    def test_substitute_other_track(self):self.man['tracks'][0]['evidence']=self.man['tracks'][1]['evidence'];self.assertRaises(Refusal,self.runcheck)
    def test_tamper(self):(self.root/self.man['tracks'][0]['evidence'][0]['path']).write_text('tamper');self.assertRaises(Refusal,self.runcheck)
    def test_escape(self):self.man['tracks'][0]['evidence'][0]['path']='../a';self.assertRaises(Refusal,self.runcheck)
    def test_empty_limitation(self):self.man['tracks'][0]['limitations']='';self.assertRaises(Refusal,self.runcheck)
    def test_forged_policy(self):self.p.write_text('{"forged":true}');self.assertRaises(Refusal,self.runcheck)
    def test_bad_policy_digest(self):self.man['policy_sha256']='0'*64;self.assertRaises(Refusal,self.runcheck)
    def test_no_promotion(self):
        for k in self.man['promotion']:
            self.man['promotion'][k]=True
            r=self.runcheck();self.assertFalse(r['claims_valid']);self.assertFalse(r['global_promotion_eligible'])
    def test_hash_rebinding(self):
        r=self.man['tracks'][0]['evidence'][0];f=self.root/r['path'];f.write_text('new content');r['sha256']=digest(f);self.assertRaises(Refusal,self.runcheck)
    def test_bool_flag(self):self.man['promotion']['request_complete_decoder']=1;self.assertRaises(Refusal,self.runcheck)
if __name__=='__main__':unittest.main()
