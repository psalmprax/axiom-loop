"""Portable exact unit controls and original Kickmix signed native controls."""
from pathlib import Path
import sys,tempfile,shutil,subprocess,unittest,random,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/research'))
from axiom_r52_phase_reduce import solve,load
from axiom_r52_block_transfer import polynomial,direct,apply,interp_route,trim
from axiom_r52_adjugate import polar,truth_pol
from axiom_r52_frame_orbits import canonical
from axiom_r52_norm import main as norm
class TestR52(unittest.TestCase):
    def test_exact_block_and_bad_derivative(self):
        r=random.Random(137)
        for L in range(1,5):
            H=[(i,[r.randrange(4096),r.randrange(4096)],[r.randrange(4096),r.randrange(4096)])for i in range(2,2+L)]
            P=polynomial(H)
            self.assertEqual(list(map(trim,P[:6])),list(map(trim,interp_route(H))))
            for a in range(2+L,17):
                n,d,e=(r.randrange(1<<24)for _ in range(3));z=(2*a)|(1<<12)
                self.assertEqual(direct(H,z,n,d,e),apply(P,z,n,d,e))
                bad=[p[:]for p in P];bad[4][0]^=1
                if n:self.assertNotEqual(direct(H,z,n,d,e),apply(bad,z,n,d,e))
    def test_phase_linear_algebra_and_negative(self):
        rows=[(10,48,frozenset((1,2))), (11,32,frozenset((1,))), (12,16,frozenset((2,))), (13,48,frozenset((3,)))]
        d,r=solve(rows);self.assertEqual(d,[10,11,12]);self.assertEqual(r['deleted_costed'],1)
        d,r=solve(rows[:-2]+rows[-1:]);self.assertEqual(d,[])
    def test_polar_exact_binary_quadratics(self):
        for a,b in [(1,2),(29,46),(63,42),(17,19),(11,11)]:
            v=sum((((a&x).bit_count()&1)&((b&x).bit_count()&1))<<x for x in range(64))
            self.assertEqual(polar(a,b),truth_pol(v))
    def test_canonical_invariant(self):
        for xs in ([1,2,4,7],[0b110,0b101,0b011],[0b10,0b111,0b101]):
            self.assertEqual(canonical(xs),canonical(list(reversed(xs))))
    def test_inverse_source_and_norm_control(self):
        r=norm(ROOT/'docs/evidence/axiom-r51/cubic-scaffold.json')
        self.assertTrue(r['scaffold_inverse_64_exact']);self.assertEqual(r['target_rank'],2);self.assertFalse(r['complete'])
    def test_native_signed_channels(self):
        try:import kickmix as km;import numpy as np
        except ImportError:self.skipTest('original Kickmix extension required')
        from omega_r9_prune_clean import parse
        cc=shutil.which('g++')
        if not cc:self.skipTest('g++ required')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);exe=p/'phase';disp=p/'disp'
            for name,b in [('axiom_r52_phase_ledger.cpp',exe),('axiom_r52_branch_displacement.cpp',disp)]:
                subprocess.run([cc,'-O2','-std=c++17',str(ROOT/'scripts/native'/name),'-o',str(b)],check=True,capture_output=True)
            reg=''.join(f'APPEND_TO_REGISTER q{i} r0\n'for i in range(4))+'REGISTER r0\n'
            def make(name,text):
                f=p/name;km.Circuit(reg+text).to_file(f,format='kmb');return f
            def sim(f):
                c=km.Circuit.from_file(f,format='kmb');s=km.Simulator(batch_size=64,seed=52,counting_operations=True);s.use_same_registers_as(c)
                x=np.array([[(v>>i)&1 for v in range(64)]for i in range(4)],bool);q=km.array([km.q(i)for i in range(4)])
                s.write_across_shots(q,x);s.do(c)
                return s.read_across_shots(q),s.read_phase_flipped_across_shots(),s.operation_statistics().num_toffoli_like
            # two identical phase terms straddle a nontrivial but irrelevant affine map
            for bad in (False,True):
                src=make(f'phase-{bad}.kmb','CCZ q0 q1 q2\nX q3\n'+('X q2\n'if bad else '')+'CCZ q0 q1 q2\n')
                ledger=p/'phase.tsv';subprocess.run([str(exe),str(src),str(ledger)],check=True,capture_output=True)
                drops,r=solve(list(load(ledger)));self.assertEqual(r['deleted_costed'],0 if bad else 2)
                if not bad:
                    opt=make('phase-opt.kmb','X q3\n');a,b=sim(src),sim(opt)
                    self.assertTrue(np.array_equal(a[0],b[0]));self.assertTrue(np.array_equal(a[1],b[1]));self.assertEqual((a[2],b[2]),(128,0))
            # Product displacement through CNOT; nonlinear gate removed, no scratch.
            for bad in (False,True):
                src=make(f'disp-{bad}.kmb','CCX q0 q1 q2\nCX q2 q3\n'+('Z q2\n'if bad else '')+'CCX q0 q1 q3\n')
                _,counts,_,secs,_=parse(src);op=np.memmap(src,dtype='u1',mode='r',offset=secs[1][0],shape=(counts[0],));a,b=map(int,np.flatnonzero(op==49))
                proof=p/'dup';proof.write_text(f'DUP {a} {b} 0 1 2 0 1 3\n');res=p/'disp.tsv';subprocess.run([str(disp),str(src),str(proof),str(res)],check=True,capture_output=True)
                self.assertEqual(bool(res.read_text()),not bad)
                if not bad:
                    self.assertEqual(list(map(int,res.read_text().split()))[-2:],[1,2])
                    opt=make('disp-opt.kmb','CX q2 q3\nCCX q0 q1 q2\n');a,b=sim(src),sim(opt)
                    self.assertTrue(np.array_equal(a[0],b[0]));self.assertTrue(np.array_equal(a[1],b[1]));self.assertEqual((a[2],b[2]),(128,64))
if __name__=='__main__':unittest.main()
