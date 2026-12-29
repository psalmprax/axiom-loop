import unittest,random,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/research'))
from axiom_loop.geometry.frame_reentry import linear_reduce,dynamic_pivot_reduce,_apply_rows,prune_pairs,ordered_schedule,project_literal,recover_factors,optimize_linear_runs
from axiom_loop.geometry.rectangular_geometry import expand_tile,infer_rectangular,literal_bilinear_table,fuse_linear_inputs
from axiom_loop.geometry.bilinear_native import adaptive_gate_list,verify_gate_list
from axiom_loop.geometry.field_geometry import field_grid,synthesize,verify_terms
from axiom_geo_chart_schedule import independent_poly
from axiom_geo_r5_refeed import reorder_groups,depth

class TestFrameReentry(unittest.TestCase):
    def test_dynamic_and_bidirectional_linear(self):
        r=random.Random(15)
        for n in (3,6,12):
            for _ in range(3):
                g=[(33,*r.sample(range(n),2))for j in range(6*n)]
                A=_apply_rows([1<<j for j in range(n)],g)
                for red in (dynamic_pivot_reduce(A),linear_reduce(A,seed=5,variants=3)):
                    self.assertEqual(_apply_rows(A,red),[1<<j for j in range(n)])
    def test_literal_tile_and_derivative_recovery(self):
        w=3;G=field_grid(11);T=[[0]*18 for _ in range(6)]
        for j in range(3):
            for i in range(2):
                for a in range(3):
                    for b in range(3):T[3*i+a][6*j+3*i+b]=G[a][b]<<(3*j)
        chart=infer_rectangular(T)
        ops,_=adaptive_gate_list(synthesize(11)['terms'],w,w,w)
        rect=expand_tile(ops,chart);images=[7,56,448]
        full,_=fuse_linear_inputs(rect,6,18,9,images)
        p,q,v=project_literal(full,w)
        self.assertEqual((p,q,v),(ops,rect,images))
        terms,piv=recover_factors(p,w)
        self.assertTrue(verify_terms(G,terms))
        self.assertTrue(verify_gate_list(p,G,w,w,w))
        with self.assertRaises(ValueError):project_literal(full+[(49,24,1,27)],w)
    def test_mutated_pivot_trajectory(self):
        w=3;T=field_grid(11);base,_=adaptive_gate_list(synthesize(11)['terms'],w,w,w);terms,piv=recover_factors(base,w)
        order=list(range(len(terms)));order.reverse()
        p=list(piv);p[0]=(-1,-1,-1)
        result,_=ordered_schedule(terms,order,p,w,lookahead=4,penalty=0.5,dynamic_terminal=True)
        self.assertTrue(verify_gate_list(result,T,w,w,w))
        opt,_=optimize_linear_runs(result,w);self.assertEqual(independent_poly(opt,9),independent_poly(result,9))
    def test_commutation_cancellation(self):
        yes=[(33,0,1),(49,0,2,3),(33,0,1)]
        no=[(33,0,1),(49,1,2,3),(33,0,1)]
        a,n=prune_pairs(yes);self.assertEqual(n,2);self.assertEqual(independent_poly(a,4),independent_poly(yes,4))
        a,n=prune_pairs(no);self.assertEqual(n,0);self.assertEqual(a,no)
    def test_depth_permutation_equivalence(self):
        g=[(49,0,1,4),(49,2,3,4),(49,0,5,6)]
        for a in [reorder_groups(g),reorder_groups(g,True)]:
            self.assertEqual(independent_poly(a,7),independent_poly(g,7))
        self.assertEqual(depth(g),1)
        with self.assertRaises(ValueError):reorder_groups([(49,0,1,2),(49,2,3,4)])
if __name__=='__main__':unittest.main()
