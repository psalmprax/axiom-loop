import copy,json,random,unittest
from axiom_gtc.omega_chart_compiler import compile_chart,from_affine_rows,cost,Unsupported
from axiom_gtc.omega_quadratic_decoder import synthesize_decoder
from axiom_gtc.omega_affine_shear import discover
from apedp_dyn.omega_chart_certificate import verify_chart,check_affine_entry,verify_decoder,verify_monomial

def g(o,*q,b=None,h=None):return o,q,b,h

class R4Tests(unittest.TestCase):
    def test_pivot_multiple_and_carry(self):
        entry={3:[1,6],4:[2]};ops=[g('CX',3,0),g('CX',3,0),g('SWAP',1,4)]
        c=compile_chart(5,entry,ops,boundaries=[1,2,3])
        self.assertEqual(c['width'],3);self.assertGreater(c['pivots'],0)
        self.assertEqual(verify_chart(5,entry,ops,c,boundaries=[1,2,3])['status'],'EXACT_ON_ENTRY_CHART')
        for bad in [copy.deepcopy(c),copy.deepcopy(c)]:
            if bad is None:continue
            bad['pivots']+=1
            with self.assertRaises(ValueError):verify_chart(5,entry,ops,bad,boundaries=[1,2,3])
    def test_pivot_phase_and_mutant(self):
        entry={3:[1,6]};ops=[g('CX',3,0),g('CZ',0,1),g('CX',3,0)]
        c=compile_chart(4,entry,ops)
        verify_chart(4,entry,ops,c)
        bad=copy.deepcopy(c);bad['operations'][-1]=g('X',0)
        with self.assertRaises(ValueError):verify_chart(4,entry,ops,bad)
    def test_forward_reverse(self):
        # The omitted product is computed and uncomputed without exit cost.
        ops=[g('CCX',0,1,2),g('CZ',2,0),g('CCX',0,1,2)]
        c=compile_chart(4,{2:[]},ops,boundaries=[1,2,3])
        z=verify_chart(4,{2:[]},ops,c,boundaries=[1,2,3])
        self.assertEqual(z['source_costed'],2);self.assertEqual(z['emitted_costed'],0)
        self.assertEqual(z['exit_decode_costed'],0)
    def test_random_reservoir(self):
        entry={3:[1,6]};ops=[g('HMR',3,b=5),g('X',0)]
        c=compile_chart(4,entry,ops,random_base=100)
        self.assertEqual(verify_chart(4,entry,ops,c)['independent_random_outcomes'],1)
        self.assertEqual(c['final']['relations'],[[3,[]]])
        for mutation in ('reservoir','phase'):
            bad=copy.deepcopy(c)
            if mutation=='reservoir':bad['reservoir']=[]
            else:bad['operations'][3]=g('Z',1,h=5)
            with self.assertRaises(ValueError):verify_chart(4,entry,ops,bad)
        with self.assertRaises(ValueError):compile_chart(4,entry,ops,random_base=5)
        with self.assertRaises(Unsupported):compile_chart(4,entry,ops)
    def test_random_reservoir_measurement_transform(self):
        # Physical t appears in virtual u. Pivot u into t's slot and
        # measure virtual t with a fresh independent HMR outcome.
        entry={3:[1,6]};ops=[g('HMR',0,b=5)]
        c=compile_chart(4,entry,ops,random_base=100)
        self.assertEqual(c['pivots'],1)
        self.assertEqual(verify_chart(4,entry,ops,c)['independent_random_outcomes'],1)
    def test_quadratic_shared(self):
        q={5:[3,5,9,17],6:[3,5,9,17]};d=synthesize_decoder(q)
        self.assertEqual(d['naive_costed'],8);self.assertEqual(d['costed'],1)
        verify_decoder(7,q,d['operations'])
        source=[g('CCX',0,i,j) for i in range(1,5) for j in (5,6)]
        a=synthesize_decoder(q,zero_targets=False)
        verify_monomial(7,source,a['operations'])
        bad=a['operations'][:-1]
        with self.assertRaises(ValueError):verify_monomial(7,source,bad)
    def test_affine_entry_and_partial(self):
        rows=[(1<<2)|1,(1<<3)|2];a=from_affine_rows(4,rows,rank=2,preferred=[2,3])
        self.assertEqual(check_affine_entry(4,rows,a),2)
        with self.assertRaises(ValueError):check_affine_entry(4,rows,{2:[0]})
        ops=[g('X',0),g('PUSH_CONDITION',h=7),g('X',2),g('POP_CONDITION')]
        c=compile_chart(4,a,ops,boundaries=[1],partial=True)
        self.assertFalse(c['complete']);self.assertEqual(c['source_steps'],1)
        verify_chart(4,a,ops,c,boundaries=[1])
    def test_random_quadratic_decoders(self):
        r=random.Random(652911)
        for _ in range(100):
            q={i:[m for m in range(32) if m.bit_count()<=2 and r.randrange(2)] for i in range(5,8)}
            d=synthesize_decoder(q)
            self.assertLessEqual(d['costed'],d['naive_costed'])
            verify_decoder(8,q,d['operations'])
    def test_affine_shear(self):
        ops=[g('CCX',0,i,j) for i in range(1,6) for j in (6,7)]
        r=discover(8,ops)
        self.assertEqual(r['candidate_costed'],1)
        verify_monomial(8,ops,r['operations'])
        with self.assertRaises(Unsupported):discover(4,[g('CCX',0,1,2),g('CCX',0,2,3)])
    def test_random_charts(self):
        rng=random.Random(10923);ok=0;rejected=0
        for _ in range(240):
            n=6;entry={4:[1<<rng.randrange(4)],5:[1<<rng.randrange(4)]}
            ops=[]
            for j in range(12):
                o=rng.choice(['X','CX','CCX','SWAP','CSWAP','Z','CCZ'])
                m={'X':1,'CX':2,'CCX':3,'SWAP':2,'CSWAP':3,'Z':1,'CCZ':3}[o]
                ops.append(g(o,*rng.sample(range(n),m)))
            c=compile_chart(n,entry,ops,partial=True)
            verify_chart(n,entry,ops,c)
            if c['complete']:ok+=1
            else:rejected+=1
        self.assertGreater(ok,5);self.assertGreater(rejected,5)

class AdmissionTests(unittest.TestCase):
    def test_equal_score_rejected(self):
        from axiom_loop.research.omega_whole_admission import admission
        a={'all_sections_verified':True,'all_registers_preserved':True,'entry_audit':'PASS x','width':899,'candidate_hash':'a'*64,'source_hash':'b'*64}
        def receipt(h,seed,score):
            return {'identity':{'circuit_sha256':h*64,'salt':str(seed),'seed':seed,'verifier_sha256':'c'*64,'kickmix_sha256':'d'*64,'batch_size':2048,'num_shots':102400},'num_qubits':899,'status':'PASS_OFFICIAL_SCORE_COMPONENTS','verified_shots':102400,'value_errors':0,'phase_errors':0,'effective_error_rate':0.001,'score':score}
        c=[receipt('a',1,20),receipt('a',2,19)];b=[receipt('b',1,20),receipt('b',2,20)]
        self.assertFalse(admission(a,c,b,require_width=899)['promote_as_local_candidate'])
        c[0]['score']=19
        self.assertTrue(admission(a,c,b,require_width=899)['promote_as_local_candidate'])

if __name__=='__main__':unittest.main()
