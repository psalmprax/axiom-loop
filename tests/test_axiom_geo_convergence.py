import unittest,random,sys,json,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/research'))
from axiom_loop.geometry.convergence import block_reduce,linear_portfolio,commute_sweep,feasible_pivots,tile_cost,optimize_runs,sweep_paths
from axiom_loop.geometry.frame_reentry import _apply_rows,project_literal,recover_factors,ordered_schedule
from axiom_loop.geometry.rectangular_geometry import expand_tile,infer_rectangular,fuse_linear_inputs,literal_bilinear_table
from axiom_geo_r52_binary_review import decode
from axiom_geo_chart_schedule import independent_poly
from axiom_geo_convergence_loop import safe,metric,atomic,analyze
class TestConvergence(unittest.TestCase):
    def test_exact_block_synthesis(self):
        r=random.Random(44)
        for n in (4,8,12):
            A=_apply_rows([1<<j for j in range(n)],[(33,*r.sample(range(n),2))for _ in range(8*n)])
            for b in (2,3,4,5):
                for sparse in (False,True):self.assertEqual(_apply_rows(A,block_reduce(A,b,sparse=sparse)),[1<<i for i in range(n)])
            self.assertEqual(_apply_rows([1<<i for i in range(n)],linear_portfolio(tuple(A))),A)
    def test_sweep_through_only_commuting_stamp(self):
        ops=[(33,0,1),(33,0,2),(49,2,3,4),(33,0,1)]
        for reverse in (False,True):
            self.assertEqual(independent_poly(commute_sweep(ops,reverse),5),independent_poly(ops,5))
        self.assertNotEqual(commute_sweep(ops),ops)
    def test_literal_r5_cost_oracle_and_neighbour(self):
        p=ROOT/'docs/evidence/axiom-geo-r5-r52/binaries/primary-r5.kmb';full=decode(p)
        single,chart,images,terms,pivs=analyze(full)
        self.assertEqual(tile_cost(single,images),metric(fuse_linear_inputs(expand_tile(single,chart),48,144,72,images)[0]))
        order=list(range(99));g,actual=ordered_schedule(terms,order,pivs,lookahead=24,penalty=.2,dynamic_terminal=True)
        masks=feasible_pivots(terms,order,actual)
        self.assertTrue(all(masks[i][j]>>actual[i][j]&1 for i in order for j in range(3)))
        for reverse in (False,True):
            s=optimize_runs(commute_sweep(single,reverse))
            a=fuse_linear_inputs(expand_tile(s,chart),48,144,72,images)[0]
            self.assertEqual(independent_poly(a,288),independent_poly(full,288))
            self.assertEqual(metric(a),tile_cost(s,images))
    def test_multi_sweep_lookahead_equivalence(self):
        p=ROOT/'docs/evidence/axiom-geo-r5-r52/binaries/primary-r5.kmb';full=decode(p)
        single,chart,images,terms,pivs=analyze(full);seen=0
        for label,ops in sweep_paths(single):
            a=fuse_linear_inputs(expand_tile(ops,chart),48,144,72,images)[0]
            self.assertEqual(independent_poly(a,288),independent_poly(full,288))
            self.assertEqual(metric(a),tile_cost(ops,images));seen+=1
        self.assertEqual(seen,6)
    def test_strict_monotonic_and_atomic_state(self):
        self.assertTrue(safe((99,100),(100,100)))
        self.assertFalse(safe((100,99),(100,100)))
        self.assertFalse(safe((99,101),(100,100)))
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'state.json';atomic(p,{'stalls':0});atomic(p,{'stalls':1})
            self.assertEqual(json.loads(p.read_text()),{'stalls':1});self.assertFalse(p.with_suffix('.tmp').exists())
if __name__=='__main__':unittest.main()
