import os,random,tempfile,unittest,json
from pathlib import Path
from importlib.util import find_spec
if any(find_spec(x) is None for x in ("apedp_dyn","axiom_gtc","scientia_x")):
    raise unittest.SkipTest("AXIOM-Q integration requires companion repositories on PYTHONPATH")
from axiom_loop.quantum.model import Circuit,resources,objective
from axiom_loop.quantum.synthesis import discovery,compile_update,Unsupported
from axiom_loop.quantum.verify import certify
from axiom_loop.quantum.controller import run,Estimator
from axiom_loop.quantum.fixtures import fixture,TRAIN,TEST
from axiom_loop.quantum.real_rewrite import cancellation,parse,commute
from axiom_loop.quantum.official_gate import promotion
from axiom_gtc.gf2_quadratic import decompose,product,joint_decompose
from scientia_x.quantum_basis import frontier,basis_signature

class QuantumTests(unittest.TestCase):
    def test_exact_factor_random(self):
        r=random.Random(22)
        for n in range(2,8):
            for _ in range(20):
                p={m for m in range(1<<n) if m.bit_count()<=2 and r.randrange(2)}
                terms,lin,rank=decompose(p,n,pivot=3)
                x=set(lin)
                for a,b in terms:x^=product(a,b)
                self.assertEqual(p,x);self.assertEqual(rank,2*len(terms))
    def test_joint_random(self):
        r=random.Random(12)
        for _ in range(10):
            p=[{m for m in range(16) if m.bit_count()<=2 and r.randrange(2)} for _ in range(3)]
            ts,lin,w=joint_decompose(p,4)
            x=[set(q) for q in lin]
            for a,b,ids in ts:
                for i in ids:x[i]^=product(a,b)
            self.assertEqual(p,x)
    def test_frontier(self):
        f=frontier(3,30,17)
        self.assertEqual(len(f),len({basis_signature(p,3) for p,_ in f}))
        self.assertEqual(f,frontier(3,30,17))
        self.assertEqual(frontier(3,5,17,transfer=(((0,2),),))[1][1],'transfer')
    def test_dirty_and_phase(self):
        a=Circuit(tuple(range(6)),(5,), (('CCX',0,1,5),('Z',5),('CX',5,2),('CX',5,3),('CX',5,4),('CCX',0,1,5)))
        i,t=discovery(a)
        b=compile_update(a,i,t,method='joint')
        self.assertEqual(certify(a,b).status,'EXACT')
        self.assertEqual(resources(b)['qubits'],5)
        self.assertEqual(resources(b)['toffoli'],1)
        bad=Circuit(b.wires,b.clean,tuple(g for g in b.gates if g[0]!='CZ'))
        e=certify(a,bad);self.assertEqual(e.status,'REJECT_COUNTEREXAMPLE');self.assertIsNotNone(e.counterexample)
    def test_target_basis_and_overlapping_parities(self):
        for f in TRAIN+TEST[:-1]:
            a=fixture(f,13);i,t=discovery(a)
            for m in ('monomial','rank','joint'):
                b=compile_update(a,i,t,((0,1),(1,2)),method=m)
                self.assertEqual(certify(a,b).status,'EXACT',f)
    def test_contract(self):
        a=fixture('noncommuting',17)
        with self.assertRaises(Unsupported):discovery(a)
        bad=Circuit((0,1),(1,),(('CX',0,1),))
        self.assertEqual(certify(bad,bad).status,'REJECT_COUNTEREXAMPLE')
        logical=Circuit((0,),(),())
        self.assertEqual(certify(bad,logical).status,'REJECT_COUNTEREXAMPLE')
        with self.assertRaises(ValueError):Circuit((0,),(1,),())
    def test_no_sample_admission(self):
        c=Circuit(tuple(range(13)),(),(('CX',0,1),))
        self.assertEqual(certify(c,c).status,'SAMPLED_ONLY')
        with self.assertRaises(ValueError):run(c)
    def test_resume_and_tamper(self):
        c=fixture('scratch_fanout',7)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.json'
            a=run(c,policy='full_egd',seed=5,budget=5,checkpoint=p,stop_after=2)
            self.assertEqual(a['attempts'],2);self.assertFalse(a['complete'])
            b=run(c,policy='full_egd',seed=5,budget=5,checkpoint=p)
            z=run(c,policy='full_egd',seed=5,budget=5)
            self.assertEqual(b['best_id'],z['best_id'])
            self.assertEqual([x['action'] for x in b['events']],[x['action'] for x in z['events']])
            with self.assertRaises(ValueError):run(c,policy='full_egd',seed=6,budget=5,checkpoint=p)
            x=json.loads(p.read_text());x['events'][0]['gain']=9;p.write_text(json.dumps(x))
            with self.assertRaises(ValueError):run(c,policy='full_egd',seed=5,budget=5,checkpoint=p)
    def test_commutation_phase_and_barrier(self):
        a=['CCX q0 q1 q2','CX q3 q2','CCX q1 q0 q2','Z q2 if b1','CCX q0 q1 q2']
        b,p=cancellation(a)
        self.assertEqual(b,['CX q3 q2','Z q2 if b1','CCX q0 q1 q2'])
        self.assertEqual(len(p),1)
        self.assertFalse(commute(('Z',2),('CCX',0,1,2)))
        self.assertFalse(commute(('SWAP',2,3),('CX',0,2)))
    def test_censoring_and_calibration(self):
        e=Estimator()
        p=e.predict(dict(method='rank',path=[],pivot=0,origin='identity'),2)
        self.assertEqual(p['answer'],.5);self.assertEqual(p['path'],.5)
        self.assertEqual(p['n'],0)
    def test_official_acceptance(self):
        def r(h,c):return dict(status='PASS',verified_shots=102400,circuit_sha256=h,score=c)
        self.assertTrue(promotion('dqi',{'a':r('old',12),'b':r('old',13)},{'a':r('new',11),'b':r('new',12)},'old','new',salts=('a','b'))['promote'])
        with self.assertRaises(ValueError):promotion('dqi',{'a':r('old',12)},{'a':r('new',11)},'old','new',salts=('a',))
        bad=r('new',11);bad['status']='COMPLETE_OFFICIAL_BATCHES_SCORE_RECONSTRUCTED'
        with self.assertRaises(ValueError):promotion('dqi',{'a':r('old',12),'b':r('old',13)},{'a':bad,'b':r('new',12)},'old','new',salts=('a','b'))
    def test_holdout_unique(self):
        ids=[fixture(f,9000+i).id for f in TEST for i in range(3)]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertFalse(set(ids)&{fixture(f,1000+i).id for f in TRAIN for i in range(3)})

if __name__=='__main__':unittest.main()
