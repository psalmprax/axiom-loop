import unittest,random,copy
from axiom_loop.quantum import virtual_portfolio_r4 as r4
from axiom_loop.quantum import virtual_portfolio as r3
from apedp_dyn.vqc_batch_verifier import verify_monomial_suffix
from apedp_dyn.vqc_exact_oracle import DenseExact

class R4Tests(unittest.TestCase):
    def test_exact_random_suffix_and_full_basis(self):
        r=random.Random(741759)
        for n in (3,4,5):
            for k in range(10):
                g=[]
                for i in range(36):
                    op=r.choice(list(r3.ARITY));g.append((op,*r.sample(range(n),r3.ARITY[op])))
                g += [('Y',0),('CCX',0,1,2),('SWAP',0,2),('T',2)]
                v,h=r3.dense_exact(n,g);q=list(range(1<<n));a=r4.PreparedPortfolioR4(n,g).query(q)
                self.assertEqual(a['probabilities'],[r3.amplitude_probability(v[j],h) for j in q]);self.assertEqual(a['status'],'EXACT')
    def test_monomial_negative_and_phase_scope(self):
        g=[('H',0),('Y',0),('CCX',0,1,2)];p,s=r4.strip_suffix(g);q=[0,1,7];m=[r4.inverse_suffix(x,s) for x in q]
        receipt=verify_monomial_suffix(3,g,p,s,q,m);self.assertFalse(receipt['amplitude_phase_preserved'])
        for args in [(3,g,p,s,q,[0,0,0]),(3,g,[],g,q,m),(3,g,p,s[:-1],q,m)]:
            with self.assertRaises(ValueError):verify_monomial_suffix(*args)
    def test_prepared_novel_and_warm_and_mutation(self):
        g=[('H',0),('CX',0,1),('H',1),('H',2)];p=r4.PreparedPortfolioR4(3,g);a=p.query([0]);b=p.query([1]);c=p.query([1]);self.assertEqual(b['probabilities'],c['probabilities']);self.assertGreater(b['metrics']['backend_session_reuses'],0);self.assertEqual(c['metrics']['exact_global_cache_hits'],1)
        c['probabilities'][0]=((7,0,0,0),0);self.assertEqual(p.query([1])['probabilities'],b['probabilities']);p._g=p._g+(('X',0),)
        with self.assertRaises(ValueError):p.query([1])
    def test_rank_bound(self):
        from axiom_gtc.exact_frame_simulator import ExactFrameSimulator
        rng=random.Random(215)
        for k in range(20):
            n=5;g=[]
            for i in range(30):
                op=rng.choice(list(r3.ARITY));g.append((op,*rng.sample(range(n),r3.ARITY[op])))
            o=ExactFrameSimulator(n).run(g);self.assertLessEqual(o.support,r4.active_frame_shape(n,r3.validate(n,g))['active_frame_support_upper'])
    def test_connected_128_and_budget(self):
        n=128;g=[gate for i in range(n) for gate in [('H',i),('T',i),('H',i)]]+[('CX',i,i+1) for i in range(n-1)];p=r4.PreparedPortfolioR4(n,g);q=[0,1,(1<<n)-1];a=p.query(q);self.assertEqual(a['metrics']['factors'],128);self.assertEqual(a['metrics']['unique_factor_structures'],1);self.assertEqual(a['probabilities'][0],r4.power(((2,1,0,-1),2),128))
        n=24;g=[]
        for i in range(14):g += [('H',j) for j in range(n)]+[('T',j) for j in range(n)]+[('CX',j,j+1) for j in range(i%2,n-1,2)]
        b=r4.PreparedPortfolioR4(n,g,path_branch_budget=1,frame_support_cap=4,dense_limit=12).query([0]);self.assertEqual(b['status'],'BOUNDED_STOP');self.assertNotIn('probabilities',b)

if __name__=='__main__':unittest.main()
