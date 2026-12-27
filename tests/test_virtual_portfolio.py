"""Exact adaptive virtual computation integration and negative fixtures."""
import unittest,random,copy
from axiom_loop.quantum.virtual_portfolio import (execute,PreparedExactPortfolio,canonical_prob,
    amplitude_probability,dense_exact,ringmul,rewrite,components,choose_route)
from apedp_dyn.vqc_rewrite_verifier import verify_rewrite,verify_components


def spec(n,g,q):return {'n':n,'circuit':g,'queries':{'basis_probabilities':q}}


class VirtualPortfolioTest(unittest.TestCase):
    def test_exact_random_small_and_virtual_output_swaps(self):
        rng=random.Random(3017)
        for k in range(12):
            n=4;g=[]
            for i in range(24):
                op=rng.choice(['H','X','Y','S','T','TDG','CZ','CX','CCX','CCZ','SWAP'])
                arity=3 if op in ('CCX','CCZ') else 2 if op in ('CX','CZ','SWAP') else 1
                g.append((op,*rng.sample(range(n),arity)))
            r=execute(spec(n,g,list(range(1<<n))))
            self.assertEqual(r['status'],'EXACT');v,h=dense_exact(n,g)
            self.assertEqual(r['probabilities'],[amplitude_probability(x,h) for x in v])
            self.assertTrue(r['component_certificate']['local_projection_checked'])

    def test_rewrite_negative_and_component_relabel(self):
        g=[('H',0),('CX',1,0),('H',0),('SWAP',0,2),('S',2),('SDG',2),('X',1),('X',1)]
        r=rewrite(3,g);self.assertEqual(len(r['selected']),1);verify_rewrite(r)
        bad=copy.deepcopy(r);bad['output_permutation']=[0,1,2]
        with self.assertRaises(ValueError):verify_rewrite(bad)
        bad=copy.deepcopy(r);bad['selected'].append(('Z',0))
        with self.assertRaises(ValueError):verify_rewrite(bad)
        fs=components(3,r['selected']);self.assertTrue(verify_components(3,r['selected'],fs)['local_projection_checked'])
        b=copy.deepcopy(fs);b[0]['gates']=[]
        with self.assertRaises(ValueError):verify_components(3,r['selected'],b)

    def test_same_component_cache_binding(self):
        n=64;g=[gate for i in range(n) for gate in [('H',i),('T',i),('H',i)]]
        r=execute(spec(n,g,[0,(1<<n)-1]))
        self.assertEqual(r['identical_factor_reuses'],63);self.assertEqual(sum(r['backend_execution_counts'].values()),1)
        p=PreparedExactPortfolio(n,g);cold=p.query([0,1]);warm=p.query([0,1]);self.assertEqual(cold['probabilities'],warm['probabilities']);self.assertGreater(warm['local_exact_cache_hits'],0)
        key=next(iter(p._cache));val,tag=p._cache[key];p._cache[key]=(((0,0,0,0),0),tag)
        with self.assertRaises(ValueError):p.query([0,1])
        p=PreparedExactPortfolio(n,g);p._gates=p._gates+(('X',0),)
        with self.assertRaises(ValueError):p.query([0])

    def test_128_tensor_product_and_exact_analytic_probabilities(self):
        n=128;g=[gate for i in range(n) for gate in [('H',i),('T',i),('H',i)]];r=execute(spec(n,g,[0,(1<<n)-1]));self.assertEqual(r['identical_factor_reuses'],127);self.assertEqual(r['max_factor_width'],1)
        for j,c in enumerate(((2,1,0,-1),(2,-1,0,1))):
            w=((1,0,0,0),0)
            for _ in range(n):w=canonical_prob(ringmul(w[0],c),w[1]+2)
            self.assertEqual(w,r['probabilities'][j])

    def test_connected_magic_tail_uses_factorized_frame(self):
        n=64;g=[gate for i in range(n) for gate in [('H',i),('T',i),('H',i)]]+[('CX',i,i+1) for i in range(n-1)]
        r=execute(spec(n,g,[0,(1<<n)-1]));self.assertEqual(r['status'],'EXACT');self.assertEqual(r['max_factor_width'],64)
        self.assertEqual(r['backend_counts'],{'frame-factored':1});m=r['executions'][0]['result']['stats'];self.assertEqual(m['active_support'],128);self.assertEqual(m['cartesian_frame_support'],1<<64)

    def test_large_connected_clifford_route_and_hard_rejection(self):
        n=64;g=[('H',i) for i in range(n)] + [('CX',i,i+1) for i in range(n-1)]+ [('H',i) for i in range(n)]
        # Dense-support Clifford shape, no T. Frame proposal directly selected.
        self.assertEqual(choose_route(n,g)['routes'][0],'frame')
        r=execute(spec(n,g,[0,(1<<n)-1]));self.assertEqual(r['status'],'EXACT');self.assertEqual(r['backend_counts'],{'frame':1})
        n=24;g=[]
        for layer in range(14):g += [('H',i) for i in range(n)]+[('T',i) for i in range(n)]+[('CX',i,i+1) for i in range(layer%2,n-1,2)]
        r=execute(spec(n,g,[0]),path_branch_budget=1,frame_support_cap=4,dense_limit=12)
        self.assertEqual(r['status'],'BOUNDED_STOP');self.assertNotIn('probabilities',r)

if __name__=='__main__':unittest.main()
