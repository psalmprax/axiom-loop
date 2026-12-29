import unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/research'))
from axiom_loop.geometry.field_geometry import field_grid,synthesize,discover_tensor,verify_terms,interp_terms,transport_terms
from axiom_loop.geometry.bilinear_native import adaptive_gate_list,verify_gate_list
from axiom_loop.geometry.rectangular_geometry import literal_bilinear_table,infer_rectangular,expand_tile,fuse_linear_inputs
from axiom_geo_chart_schedule import independent_poly

class TestRefeed(unittest.TestCase):
    def setUp(self):
        self.n=3;g=field_grid(11);self.g=g
        self.T=[[0]*18 for _ in range(6)]
        for j in range(3):
            for i in range(2):
                for a in range(3):
                    for b in range(3):self.T[3*i+a][6*j+3*i+b]=g[a][b]<<(3*j)
        self.chart=infer_rectangular(self.T)
        self.ops,_=adaptive_gate_list(synthesize(11)['terms'],3,3,3)
    def test_literal_refeed_rectangle(self):
        d=self.chart;self.assertEqual(d['width'],3)
        ops=expand_tile(self.ops,d)
        self.assertEqual(literal_bilinear_table(ops,6,18,9),self.T)
        self.assertTrue(verify_gate_list(ops,self.T,6,18,9))
        # R3-style per-side output transformations require additional gates.
        self.assertLess(len(ops),6*len(self.ops))
    def test_malformed_and_mutation(self):
        t=[r[:]for r in self.T];t[0][0]^=1
        self.assertIsNone(infer_rectangular(t))
        with self.assertRaises(ValueError):literal_bilinear_table(expand_tile(self.ops,self.chart)+[(17,24)],6,18,9)
        with self.assertRaises(ValueError):expand_tile([(33,0,3)],self.chart)
    def test_linear_injection_exact(self):
        ops=expand_tile(self.ops,self.chart);images=[7,56,448]
        full,stats=fuse_linear_inputs(ops,6,18,9,images)
        append=[(op,*(q+3 if q>=24 else q for q in qq))for op,*qq in ops]
        for j,v in enumerate(images):
            append.extend((33,24+j,27+i)for i in range(9)if v>>i&1)
        self.assertEqual(independent_poly(full,36),independent_poly(append,36))
        self.assertLessEqual(stats['fused_cost'],stats['append_cost'])
        self.assertNotEqual(independent_poly(full,36),independent_poly(append+[(17,27)],36))
    def test_weighted_stochastic_frames(self):
        terms=synthesize(11)['terms']
        for slack in (0,1,3):
            g,_=adaptive_gate_list(terms,3,3,3,weights=(2,6,3),slack=slack,pivot_slack=2,seed=17,restarts=3)
            self.assertTrue(verify_gate_list(g,self.g,3,3,3))
    def test_distinct_interpolation_places(self):
        p=0x13 # GF(16), degree 2 over GF(4)
        g=field_grid(p)
        ts=interp_terms(p,2,((1,3),),rational_points=[1,3,None])
        self.assertTrue(verify_terms(g,ts))
        with self.assertRaises(ValueError):interp_terms(p,2,((1,3),),rational_points=[1,1,None])
if __name__=='__main__':unittest.main()
