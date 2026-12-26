import copy,random,unittest
from axiom_gtc.omega_triple_pivot import exchange,synthesis,inverse,apply
from axiom_gtc.omega_chart_compiler import Chart,compile_chart,direct,Unsupported
from apedp_dyn.omega_chart_certificate import verify_chart
from axiom_gtc.omega_actual_tower import polynomial_tensor,recover_terms
from scientia_x.omega_field_isotopy import discover
from apedp_dyn.omega_field_isotopy_certificate import product,verify,verify_terms
from omega.omega_probe_reduction import reduce_probes
from axiom_loop.research.omega_exact_portfolio import choose
class R6(unittest.TestCase):
    def test_conditional_group(self):
        import itertools
        matrices=[]
        for a,b,c in itertools.product(range(1,8),repeat=3):
            try:inverse((a,b,c));matrices.append((a,b,c))
            except Unsupported:pass
        self.assertEqual(len(matrices),168);rng=random.Random(4813)
        for _ in range(100):
            mats=rng.sample(matrices,4);ops=synthesis(mats,[3,4],[0,1,2])
            for x in range(32):
                y=x
                for o,q,_,__ in ops:
                    if all(y>>p&1 for p in q[:-1]):y^=1<<q[-1]
                self.assertEqual(y,(x&24)|apply(mats[x>>3],x&7))
    def test_triple_chart(self):
        e={5:[1,9,10],6:[2,9,10],7:[4,25]}
        c=Chart.make([0,1,2,3,4],{q:frozenset(v) for q,v in e.items()})
        nxt,po=exchange(c,(5,6,7),(0,1,2),128,4,8)
        self.assertEqual(list(nxt.slots),[5,6,7,3,4])
        # Exact checker interprets actual physical gate sequence and chart,
        # not just the synthesis engine's inverse formula.
        def step(c,g,depth,n,cap,deg,*a):
            nc,p=exchange(c,(5,6,7),(0,1,2),cap,deg,n)
            nn,op=direct(nc,g,depth,cap,deg,n)
            return nn,op,[(nc,p)]
        g=[('Z',(5,),None,None)]
        r=compile_chart(8,e,g,max_degree=4,advance_fn=step)
        verify_chart(8,e,g,r)
        bad=copy.deepcopy(r);bad['operations'].pop(0)
        with self.assertRaises(ValueError):verify_chart(8,e,g,bad)
    def test_field_isotopy(self):
        # Irreducible GF12 polynomial verified independently; field-24 test
        # uses the actual first region's recovered polynomial.
        for n,p in [(12,4179),(24,29681291)]:
            T=[[product(1<<i,1<<j,p) for j in range(n)] for i in range(n)]
            r=discover(T);verify(T,r)
            terms=recover_terms(r);self.assertEqual(len(terms),42 if n==12 else 99);verify_terms(T,terms)
            bad=list(terms);a,b,c=bad[0];bad[0]=(a,b,c^1)
            with self.assertRaises(ValueError):verify_terms(T,bad)
    def test_probe_reduction(self):
        h=['a','b','c'];q=[{'cost':2,'intervals':{'a':[0,0],'b':[1,1],'c':[0,0]}},{'cost':1,'intervals':{'a':[0,0],'b':[1,1],'c':[0,0]}}]
        self.assertEqual(reduce_probes(h,q),[1])
    def test_portfolio(self):
        a={'start':0,'end':4,'source_ops':5,'source_ccx':2,'accepted':True,'replacement':[(49,[0,1,2]),(49,[0,1,3]),(33,[0,1])]}
        b={**a,'replacement':[(49,[0,1,2]),(49,[0,1,3])]}
        r=choose([a],[b]);self.assertEqual(r['regions'][0]['variant'],'tower');self.assertFalse(r['competition_promotion'])
if __name__=='__main__':unittest.main()
