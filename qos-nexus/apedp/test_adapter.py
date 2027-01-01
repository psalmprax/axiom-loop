import copy,json,unittest
from adapter import P,ROOT,certify,digest,load,Refusal
from compose import compose
from compose_upgrade import upgraded
from phase_verify import verify,runs
def c(n,g,measure=None):return dict(version='qos.circuit.v1',qubits=n,gates=g,measure=[]if measure is None else measure)
def cert(a,b):return certify(a,b,source_sha=digest(a),candidate_sha=digest(b))
class Controls(unittest.TestCase):
 def test_equal_entangled_phase(self):
    a=c(4,[['CCX',0,1,2],['Z',3],['CCX',1,0,2]])
    b=c(4,[['Z',3]])
    self.assertTrue(cert(a,b)['passed'])
 def test_unequal_signed_phase(self):
    a=c(3,[['CCX',0,1,2],['Z',2],['CCX',0,1,2]])
    with self.assertRaises(ValueError):cert(a,c(3,[['Z',2]]))
 def test_hash_mismatch(self):
    a=c(2,[['CX',0,1]])
    with self.assertRaises(ValueError):certify(a,a,source_sha='0'*64,candidate_sha=digest(a))
 def test_semantically_changed_even_rehashed(self):
    a=c(3,[['CCX',0,1,2]])
    with self.assertRaises(ValueError):cert(a,c(3,[['CX',0,2]]))
 def test_unsupported(self):
    for g in [['H',0],['HMR',0],['CCX',True,1,2],['CX',0,0]]:
        a=c(3,[g])
        with self.assertRaises(ValueError):cert(a,a)
 def test_measurement_order(self):
    a=c(2,[['CX',0,1]],[0,1])
    with self.assertRaises(ValueError):cert(a,c(2,[['CX',0,1]],[1,0]))
 def test_width129_branch(self):
    g=[['CX',0,i]for i in range(1,129)]
    a=c(129,g);b=c(129,list(reversed(g)))
    r=cert(a,b);self.assertEqual(r['components_split_on_persistent_control'],1);self.assertEqual(r['applied_apedp_calls'],2)
    with self.assertRaises(ValueError):cert(a,c(129,g+[['X',0]]))
 def test_cross_component_false_equivalence(self):
    a=c(4,[['CX',0,1],['CX',2,3]])
    with self.assertRaises(ValueError):cert(a,c(4,[['CX',0,1],['CX',2,3],['CX',1,2]]))
 def fixture(self):
    return [load(P/'primary.json'),load(P/'heldout.json'),load(ROOT/'qos-r3/program/results/stable10m/program.json'),load(ROOT/'qos-r4/engine/results/10m-integrated.json'),load(P.parent/'campaign.json')]
 def test_composition_forged_receipt(self):
    p,h,pr,r,camp=self.fixture();p['rows'][0]['candidate_gates']+=1
    with self.assertRaises(ValueError):compose(p,h,pr,r,camp)
 def test_composition_overlap(self):
    p,h,pr,r,camp=self.fixture();pr['tiles'][1]['offset']=0
    with self.assertRaises(ValueError):compose(p,h,pr,r,camp)
 def test_composition_wrong_template(self):
    p,h,pr,r,camp=self.fixture();pr['tiles'][0]['template_sha256']=h['candidate_sha256']
    with self.assertRaises(ValueError):compose(p,h,pr,r,camp)
 def test_candidate_bad_phase_matrix_rehash(self):
    a=load(P.parent/'scientia/results/certificate.json');r=load(P.parent/'scientia/results/receipt.json')
    a['records'][0]['matrix'][0]+=1;r['candidate_sha256']=digest(a)
    with self.assertRaises(ValueError):verify(a,r)
 def test_candidate_bad_recurrence_rehash(self):
    a=load(P.parent/'scientia/results/certificate.json');r=load(P.parent/'scientia/results/receipt.json')
    a['records'][0]['lambda']=4;r['candidate_sha256']=digest(a)
    with self.assertRaises(ValueError):verify(a,r)
 def test_candidate_wrong_parent(self):
    a=load(P.parent/'scientia/results/certificate.json');r=load(P.parent/'scientia/results/receipt.json')
    a['parent_sha256']='0'*64;r['candidate_sha256']=digest(a)
    with self.assertRaises(ValueError):verify(a,r)
 def test_upgrade_forged_receipt(self):
    p,h,pr,r,camp=self.fixture();a=load(P/'primary-nexus.json');b=load(P/'heldout-nexus.json');ids=[digest(a),digest(b)];a['rows'][0]['width']+=1
    with self.assertRaises(ValueError):upgraded(a,b,pr,r,camp,[p,h],trusted_upgrade_receipt_ids=ids)
if __name__=='__main__':unittest.main()
