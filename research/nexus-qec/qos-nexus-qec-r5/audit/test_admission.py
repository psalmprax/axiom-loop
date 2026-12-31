import unittest,tempfile,json,copy
from pathlib import Path
from admission import *
class Gate(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.campaign='test';self.contract=dict(family=MODEL,p='1/1000',rounds=31,noise='gate_idle_readout_reset')
    self.producers={};self.pins={}
    self.r={'problem_id':'test','model_contract':self.contract,'logical_target':N,'modeled_physical':123,'evidence_kind':'mathematical_bound','claimed_joint_upper':'1/100000000000000000000000','basis_rows':[]}
    for b in 'xz':
        refs=[]
        for kind in ('source','decoder'):
            p=self.root/(b+kind);p.write_text(b+kind);refs.append({'path':p.name,'sha256':sha(p)})
        self.producers[b]=dict(model_sha256=b+'model',source_sha256=refs[0]['sha256'],decoder_sha256=refs[1]['sha256'])
        p=self.root/(b+'proof.json');u='1/2000000000000000000000000000000'
        p.write_text(json.dumps(dict(passed=True,problem_id='test',basis=b,scope=MODEL,unit='per-memory-per-basis',upper=u,**self.producers[b])))
        self.pins[b]=sha(p)
        self.r['basis_rows'].append(dict(basis=b,source_ref=refs[0],decoder_ref=refs[1],proof_ref={'path':p.name,'sha256':sha(p)},model_sha256=b+'model',unit='per-memory-per-basis',upper=u))
 def tearDown(self):self.tmp.cleanup()
 def launch(self,r):return admit(r,root=self.root,expected_campaign='test',expected_contract=self.contract,expected_producers=self.producers,expected_proof_pins=self.pins)
 def test_valid(self):self.assertTrue(self.launch(self.r)['target_admitted'])
 def test_tampering(self):
    variants=[]
    for k,v in [('problem_id','other'),('logical_target',1),('claimed_joint_upper','0'),('modeled_physical',False)]:
        r=copy.deepcopy(self.r);r[k]=v;variants.append(r)
    r=copy.deepcopy(self.r);r['model_contract']['rounds']=32;variants.append(r)
    r=copy.deepcopy(self.r);r['model_contract']['family']='ideal-endpoint';variants.append(r)
    r=copy.deepcopy(self.r);r['basis_rows']=[r['basis_rows'][0]];variants.append(r)
    for k,v in [('model_sha256','forged'),('upper','0'),('unit','joint'),('source_ref',{'path':'xdecoder','sha256':self.producers['x']['decoder_sha256']})]:
        r=copy.deepcopy(self.r);r['basis_rows'][0][k]=v;variants.append(r)
    for v in variants:
        with self.assertRaises((ValueError,KeyError)):self.launch(v)
 def test_rehashed_proof_refused(self):
    r=copy.deepcopy(self.r);p=self.root/'xproof.json';z=json.loads(p.read_text());z['upper']='0';p.write_text(json.dumps(z));r['basis_rows'][0]['proof_ref']['sha256']=sha(p);r['basis_rows'][0]['upper']='0'
    with self.assertRaises(ValueError):self.launch(r)
 def test_sample(self):
    r=copy.deepcopy(self.r);r['evidence_kind']='sample_only'
    for b in r['basis_rows']:
        b.pop('proof_ref');b.update(shots=1000000,failures=0)
    result=self.launch(r);self.assertFalse(result['target_admitted']);self.assertEqual(result['confidence_joint_upper'],1)
    r['basis_rows'][0]['shots']=0
    with self.assertRaises(ValueError):self.launch(r)
if __name__=='__main__':unittest.main()
