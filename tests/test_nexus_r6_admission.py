import copy,itertools,json,os,tempfile,unittest
from pathlib import Path
from axiom_loop.nexus.admission_r6 import EvidenceIndex, verify, enc
from axiom_loop.nexus.ledger import content_id,Ledger

def make(n):
    body={};reviews={};nodes=[]
    for i in range(n):
        v={'producer':'p','payload':{'i':i},'sources':[] if i<2 else sorted([nodes[i-2],nodes[i-1]])};k=content_id('axiom-nexus/evidence/v1',v)
        body[k]=v;reviews[k]=[{'reviewer':'v','verdict':'pass','receipt_sha256':'5'*64}];nodes.append(k)
    return body,reviews,nodes

class MerkleAdmissionTests(unittest.TestCase):
    def test_exact_fibonacci_ancestry(self):
        b,r,n=make(9);idx=EvidenceIndex(b,r,'1'*64,'2'*64,'3'*64)
        for i,k in enumerate(n):
            v=verify(idx.prove([k]),idx.commitment,[k]);self.assertEqual(v['ancestors'],i+1 if i>=2 else 1);self.assertTrue(v['targets'][k])
    def test_multiproof_non_power_of_two(self):
        b,r,n=make(5);idx=EvidenceIndex(b,r,'1'*64,'2'*64,'3'*64)
        t=[n[0],n[1]];p=idx.prove(t);v=verify(p,idx.commitment,t)
        self.assertEqual(v['ancestors'],2);self.assertLess(len(enc(p)),sum(len(enc(idx.prove([k])))for k in t))
    def test_tampering(self):
        b,r,n=make(5);idx=EvidenceIndex(b,r,'1'*64,'2'*64,'3'*64);p=idx.prove([n[2]])
        for mut in ('drop_leaf','drop_sibling','tamper_sibling','tamper_review','tamper_target','extra_leaf','reorder_leaf'):
            x=copy.deepcopy(p)
            if mut=='drop_leaf':x['leaves'].pop()
            elif mut=='drop_sibling':x['siblings'].pop()
            elif mut=='tamper_sibling':x['siblings'][0]['hash']='4'*64
            elif mut=='tamper_review':x['leaves'][0]['record']['reviews'][0]['verdict']='fail'
            elif mut=='tamper_target':x['target_bodies'][n[2]]['payload']['i']=100
            elif mut=='extra_leaf':x['leaves'].append(x['leaves'][-1])
            else:x['leaves'].reverse()
            with self.assertRaises(ValueError,msg=mut):verify(x,idx.commitment,[n[2]])
    def test_late_review_and_stale_anchor_refusal(self):
        b,r,n=make(4);a=EvidenceIndex(b,r,'1'*64,'2'*64,'3'*64);pr=a.prove([n[-1]])
        r[n[0]].append({'reviewer':'v2','verdict':'fail','receipt_sha256':'6'*64});new=EvidenceIndex(b,r,'7'*64,'2'*64,'3'*64)
        self.assertTrue(verify(pr,a.commitment,[n[-1]])['targets'][n[-1]])
        self.assertFalse(verify(new.prove([n[-1]]),new.commitment,[n[-1]])['targets'][n[-1]])
        with self.assertRaises(ValueError):verify(pr,new.commitment,[n[-1]])
    def test_untrusted_root_or_wrong_target(self):
        b,r,n=make(3);i=EvidenceIndex(b,r,'1'*64,'2'*64,'3'*64);p=i.prove([n[0]])
        with self.assertRaises(ValueError):verify(p,None,[n[0]])
        with self.assertRaises(ValueError):verify(p,i.commitment,[n[1]])
    @unittest.skipUnless(os.environ.get('NEXUS_R6_CUSTODY_OUTPUT'),'actual evidence output not supplied')
    def test_actual_r5_archive(self):
        root=Path(os.environ['NEXUS_R6_CUSTODY_OUTPUT']);summary=json.loads((root/'study.json').read_bytes())
        for name,run in summary['runs'].items():
            commitment=json.loads((root/(name+'-commitment.json')).read_bytes());self.assertEqual(commitment,run['commitment'])
            for row in run['queries']:
                proof=json.loads((root/f"{name}-{row['unit']}-proof.json").read_bytes());receipt=verify(proof,commitment,list(row['targets']))
                self.assertEqual(receipt,{k:v for k,v in row.items()if k!='unit'})
        self.assertEqual(summary['exhaustive_small_target_subsets'],2036)
        self.assertEqual(summary['scale']['nodes'],1024)
