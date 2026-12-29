import json,random,subprocess,tempfile,shutil,sys,unittest
from pathlib import Path
from axiom_loop.geometry.charts import *
from axiom_loop.geometry.engine import GeometryEngine,verify_receipt
from axiom_loop.geometry.invariants import infer,signature,ident
from axiom_loop.geometry.normal_forms import normal_form,evaluate
from axiom_loop.geometry.transfer import RuleAtlas
from axiom_loop.geometry.reversible import compile_certificate
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/research'))

class TestGeo(unittest.TestCase):
    def test_exact_common_factor_and_tamper(self):
        x=truth(4);t=[x[1]&(x[2]^x[3])]
        c,m=discover(4,t,beam=4,max_gates=2)
        self.assertEqual(c.and_count,1);self.assertTrue(verify(c,t))
        self.assertFalse(verify(c,[t[0]^1]))
        self.assertGreater(anf_baseline(4,t).and_count,c.and_count)
        with self.assertRaises(ValueError):verify(Certificate(4,((1<<40,2),),(32,)),t)
    def test_chart_basis_canonical(self):
        self.assertEqual(Basis([7,3,4]).key(),Basis([3,4]).key())
    def test_clifford_phase_geometry(self):
        n=4;p=tuple(range(16));phase=sum(int(bool((x&1) and (x&2)and (x&4)))<<x for x in range(16))
        c=normal_form(n,p,phase,2);self.assertEqual(c['cost'],1)
        self.assertTrue(all(evaluate(n,c['normal'],x)==(x,(phase>>x)&1)for x in range(16)))
    def test_hidden_invariant(self):
        A=[[0,1],[1,0]]
        r=infer([A],'symmetric')
        self.assertTrue(r['nondegenerate'])
        r=infer([[[2,0],[0,2]]],'symmetric')
        self.assertEqual(r['invariant_space_dimension'],0);self.assertFalse(r['nondegenerate'])
        self.assertEqual(signature([[0,1],[1,0]]),(1,1,0))
    def test_symmetry(self):
        from axiom_r51_reassembly import power
        t=[sum(((power(x,6,11)>>j)&1)<<x for x in range(8))for j in range(3)]
        g,checked=linear_symmetry_group(3,t)
        self.assertEqual((checked,len(g)),(168,168))
    def test_learned_rule_transfer(self):
        x=truth(3);t=[x[1]&x[2]]
        c,_=discover(3,t,beam=4,max_gates=2);a=RuleAtlas();a.add(c,t)
        other=[(x[1]^x[2])&x[3]^x[1]];z=a.lookup(3,other)
        self.assertIsNotNone(z);self.assertEqual(z.and_count,1);self.assertTrue(verify(z,other))
        self.assertIsNone(a.lookup(3,[x[1]&x[2]&x[3]]))
    def test_unified_receipt(self):
        p={'kind':'boolean','input_bits':3,'target':[truth(3)[1]&(truth(3)[2]^truth(3)[3])]}
        e=GeometryEngine();r=e.boolean(p['input_bits'],p['target'],beam=4,max_gates=2)
        self.assertTrue(verify_receipt(p,r));r['certificate']['outputs']=[0];self.assertFalse(verify_receipt(p,r))
        q={'kind':'invariant','field':'GF2','transformations':[[[1,1],[0,1]]]}
        r=e.invariant(q['transformations'],field='GF2');self.assertTrue(verify_receipt(q,r))
    def test_native_signed_channel_and_lifted_chart(self):
        try:import kickmix as km
        except ImportError:self.skipTest('original Kickmix extension required')
        from axiom_geo_native_validation import check
        from axiom_geo_chart_review import parse
        from axiom_geo_seed import seed
        x=truth(4);target=[x[1]&(x[2]^x[3])]
        c,_=discover(4,target);r=check(c,target,random.Random(42));self.assertEqual(r['actual_active_per_shot'],1)
        c,t=seed(ROOT/'docs/evidence/axiom-r51/cubic-scaffold.json');r=check(c,t,random.Random(42));self.assertEqual(r['actual_active_per_shot'],20)
        cc=shutil.which('g++')
        if not cc:self.skipTest('g++ required')
        with tempfile.TemporaryDirectory()as d:
            p=Path(d);exe=p/'scan';subprocess.run([cc,'-O2','-std=c++17',str(ROOT/'scripts/native/axiom_geo_pair_geometry.cpp'),'-o',str(exe)],check=True,capture_output=True)
            reg=''.join(f'APPEND_TO_REGISTER q{i} r0\n'for i in range(4))+'REGISTER r0\n'
            for op in ('CCX','CCZ'):
                source=p/f'{op}.kmb';out=p/f'{op}.tsv'
                km.Circuit(reg+f'{op} q0 q1 q2\nCX q3 q1\n{op} q0 q1 q2\nCX q3 q1\n').to_file(source,format='kmb')
                subprocess.run([str(exe),str(source),str(out),'2','100'],check=True,capture_output=True)
                rows=list(parse(out));self.assertEqual(len(rows),1)
                r=rows[0];nf=normal_form(r['n'],r['permutation'],r['phase'],r['cost'])
                self.assertIsNotNone(nf);self.assertEqual(nf['cost'],1)
if __name__=='__main__':unittest.main()
