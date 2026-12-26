"""R9 cross-repository exact and negative regressions."""
import json,struct,subprocess,tempfile,unittest,sys
from pathlib import Path
import numpy as np
from scientia_x.omega_partial_field import complete,complete_symmetry
from apedp_dyn.omega_partial_field_certificate import verify_completion
from apedp_dyn.omega_clean_projection_certificate import certify
from axiom_gtc.omega_interval_allocation import allocate
from apedp_dyn.omega_interval_certificate import verify_allocation
from omega.omega_partial_dynamics import fit,experiment
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/research'))
from omega_r9_prune_clean import splice
T=json.loads((ROOT/'docs/evidence/omega-r6-actual-tensor.json').read_text())['tensor']
class R9(unittest.TestCase):
    def test_partial_exact(self):
        O=[r[:] for r in T]
        for j in range(1,8):O[j][j]=None
        O[4][7]^=1
        r=complete(O,attempts=16,seed=9026)
        self.assertEqual(verify_completion(O,r,1)['tensor'],T)
    def test_symmetry_completion(self):
        O=[r[:] for r in T]
        for j in range(1,20):O[j][j]=None
        r=complete_symmetry(O,attempts=8)
        self.assertEqual(verify_completion(O,r,0)['tensor'],T)
    def test_incomplete_anchors_abstain(self):
        O=[[None for _ in r] for r in T]
        self.assertEqual(complete(O)['status'],'NO_HYPOTHESIS')
        self.assertEqual(complete_symmetry(O)['status'],'NO_HYPOTHESIS')
    def test_mutated_receipt_rejected(self):
        r=complete(T,attempts=16)
        r['certificate']['left_to_poly'][0]=0
        with self.assertRaises(ValueError):verify_completion(T,r,0)
    def test_overbudget(self):
        O=[r[:] for r in T];O[0][0]^=1;O[1][1]^=1
        self.assertNotEqual(complete(O,attempts=16)['status'],'CANDIDATE_COMPLETION')
    def test_exact_zero_lifetimes(self):
        x=[(7,0,3,'ZERO'),(8,3,7,'HMR'),(7,7,9,'END')]
        self.assertEqual(verify_allocation(x,allocate(x))['peak_slots'],1)
    def test_local_proofs(self):
        self.assertEqual(certify()['assignments'],20)
    def test_nonlinear_incomplete(self):
        r=experiment(4)
        self.assertEqual(r['robust_wins'],4);self.assertLess(r['max_energy_identity_error'],1e-12)
    def test_unidentifiable(self):
        with self.assertRaises(ValueError):fit(np.zeros((20,2)),np.zeros(20),True)
    def test_native_royal(self):
        # q0 registered, q1 and q2 clean. Only first CX and final equal SWAP
        # are removable; q1's guarded HMR must not be assumed an unconditional reset.
        g=[(33,[1,0]),(17,[1]),(17,[1]),(17,[2]),(129,[]),(80,[2]),(1,[]),(34,[1,3]),(33,[0,2])]
        cols={k:bytearray() for k in range(1,12)}
        for op,q in g:
            cols[1].append(op)
            for k,v in zip({0:[],1:[7],2:[5,6],3:[2,3,4]}[len(q)],q):cols[k].extend(struct.pack('<I',v))
            if (op&127)&64:cols[8].extend(struct.pack('<I',0))
            if op&128:cols[9].extend(struct.pack('<I',0))
        reg=struct.pack('<II',1,1)+b'a'+struct.pack('<I',0x80000000)
        h=bytes(16)+struct.pack('<4I9Q',2,4,1,1,len(g),0,len(cols[5])//4,len(cols[7])//4,len(cols[8])//4,len(cols[9])//4,0,0,0)
        data=h+struct.pack('<QQ',0,len(reg))+reg+b''.join(struct.pack('<QQ',k,len(v))+v for k,v in cols.items())
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);b=d/'scan';p=d/'src.kmb';p.write_bytes(data);lif=d/'life';noop=d/'noop'
            cpp=ROOT.parent/'science/apedp_dyn/omega_clean_lifetimes.cpp'
            subprocess.run(['g++','-std=c++17','-O2',str(cpp),'-o',str(b)],check=True)
            r=subprocess.run([b,p,lif,noop],check=True,capture_output=True,text=True)
            stat=json.loads(r.stderr);self.assertEqual(stat['identity_gates'],2)
            self.assertIn('1\t1\t3\tZERO',lif.read_text());self.assertNotIn('2\t3\t6\tHMR',lif.read_text())
            w=splice(p,d/'dest.kmb',noop)
            self.assertEqual(w['saved'],2)
            self.assertEqual(w['candidate_operations'],len(g)-2)
            self.assertTrue(w['nonquantum_columns_byte_identical'])
if __name__=="__main__":unittest.main()
