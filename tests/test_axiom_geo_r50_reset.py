"""Reset is a hard geometry-window boundary, not a removable operation."""
from pathlib import Path
import tempfile,unittest,subprocess,shutil
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'scripts/research'))
from axiom_loop.geometry.field_geometry import field_grid,synthesize
from axiom_loop.geometry.bilinear_native import gate_list,circuit_text,tile_shared_left,verify_gate_list,adaptive_gate_list
from axiom_geo_native_tensor_review import load
from axiom_geo_chart_schedule import read_ops
class TestR50Reset(unittest.TestCase):
    def test_tiled_geometry_and_mutation(self):
        n=3;lanes=3;g=field_grid(11)
        ops,_=adaptive_gate_list(synthesize(11)['terms'],n,n,n)
        tiled=tile_shared_left(ops,n,n,n,lanes)
        table=[[g[i][j%n]<<(n*(j//n))for j in range(lanes*n)]for i in range(n)]
        self.assertTrue(verify_gate_list(tiled,table,n,lanes*n,lanes*n))
        self.assertFalse(verify_gate_list(tiled+[(17,n+lanes*n)],table,n,lanes*n,lanes*n))
        self.assertLess(len(tiled),lanes*len(ops))
        with self.assertRaises(ValueError):tile_shared_left([(33,0,n)],n,n,n,lanes)
    def test_depth_overlay_matches_literal_candidate(self):
        try:import kickmix as km
        except ImportError:self.skipTest('original Kickmix required')
        cc=shutil.which('g++')
        if not cc:self.skipTest('g++ required')
        with tempfile.TemporaryDirectory()as d:
            p=Path(d);src=p/'src.kmb';dst=p/'dst.kmb';ov=p/'overlay.tsv'
            reg=''.join(f'APPEND_TO_REGISTER q{i} r0\n'for i in range(3))+'REGISTER r0\n'
            original='R q0\nCX q0 q1\nCX q0 q1\nCCX q0 q1 q2\n'
            replacement='R q0\nCCX q0 q1 q2\n'
            km.Circuit(reg+original).to_file(src,format='kmb')
            km.Circuit(reg+replacement).to_file(dst,format='kmb')
            # Register instructions are stored separately from op columns.
            ov.write_text('W 1 4\n49 0 1 2\n')
            for name in ('axiom_geo_depth_overlay','axiom_ir_r4_reaction_depth'):
                subprocess.run([cc,'-O2','-std=c++17',str(ROOT/f'scripts/native/{name}.cpp'),'-o',str(p/name)],check=True,capture_output=True)
            import json
            expected=json.loads(subprocess.check_output([str(p/'axiom_ir_r4_reaction_depth'),str(dst)],text=True))['reaction_depth']
            got=subprocess.check_output([str(p/'axiom_geo_depth_overlay'),str(src),str(ov)],text=True).split()
            self.assertEqual(list(map(int,got)),[expected,1,2])
    def test_reset_boundary_and_complete_scan(self):
        try:import kickmix as km
        except ImportError:self.skipTest('original Kickmix required')
        cc=shutil.which('g++')
        if not cc:self.skipTest('g++ required')
        ops,_=gate_list(synthesize(11)['terms'],3,3,3,optimized=False)
        text=circuit_text(ops,3,3,3)
        instructions='\n'.join(x for x in text.splitlines() if not (x.startswith('APPEND') or x.startswith('REGISTER')))
        with tempfile.TemporaryDirectory()as d:
            p=Path(d);src=p/'src.kmb'
            km.Circuit(text+'R q0\n'+instructions+'\n').to_file(src,format='kmb')
            for name in ('tensor_windows','window_replay'):
                subprocess.run([cc,'-O2','-std=c++17',str(ROOT/f'scripts/native/axiom_geo_{name}.cpp'),'-o',str(p/name)],check=True,capture_output=True)
            out=p/'chart.tsv';literal=p/'literal.tsv'
            subprocess.run([str(p/'tensor_windows'),str(src),str(out),'0','12000'],check=True,capture_output=True)
            subprocess.run([str(p/'window_replay'),str(src),str(out),str(literal)],check=True,capture_output=True)
            charts=list(load(out));self.assertEqual(len(charts),2)
            self.assertLess(charts[0]['end'],charts[1]['start'])
            self.assertEqual([x['cost']for x in charts],[6,6])
            self.assertTrue(all(g[0] in(17,33,34,49)for ops in read_ops(literal).values()for g in ops))
if __name__=='__main__':unittest.main()
