import json,random,unittest,sys,tempfile
from pathlib import Path
from axiom_loop.geometry.field_geometry import *
from axiom_loop.geometry.algebra_geometry import discover_product_algebra,verify_product_algebra
from axiom_loop.geometry.paired_geometry import recover_pair,verify_pair
from axiom_loop.geometry.tensor_charts import recover_quadratic
from axiom_loop.geometry.polar_geometry import compress,verify_polar
from axiom_loop.geometry.bilinear_native import gate_list,adaptive_gate_list,verify_gate_list
from axiom_loop.geometry.engine import GeometryEngine,verify_receipt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/research'))
from axiom_geo_field_tensor_benchmark import scramble,transform,paired_table,slices
class TestR2(unittest.TestCase):
    def test_scrambled_field_recovery_and_mutation(self):
        r=random.Random(12);n=12;p=0x1053;g=field_grid(p)
        A,B,C=(scramble(n,r)for _ in range(3));t=transform(g,A,B,C)
        d=discover_tensor(t);self.assertEqual(d['rank'],42);self.assertTrue(verify_field(t,d['certificate']));self.assertTrue(verify_terms(t,d['terms']))
        t[0][0]^=1;self.assertIsNone(recover_field(t));self.assertFalse(verify_field(t,d['certificate']))
    def test_mixed_degree_interpolation(self):
        for n,k in [(6,15),(8,24),(12,42),(16,60),(24,99)]:
            p=modulus(n);g=synthesize(p);self.assertEqual(g['rank'],k);self.assertTrue(verify_terms(field_grid(p),g['terms']))
    def test_product_field_chart(self):
        a,b=field_grid(7),field_grid(11);t=[[0]*5 for _ in range(5)]
        for i in range(2):
            for j in range(2):t[i][j]=a[i][j]
        for i in range(3):
            for j in range(3):t[2+i][2+j]=b[i][j]<<2
        rng=random.Random(532);t=transform(t,*[scramble(5,rng)for i in range(3)])
        d=discover_product_algebra(t);self.assertIsNotNone(d);self.assertEqual(sorted(x['dimension']for x in d['components']),[2,3])
        self.assertEqual(d['rank'],9);self.assertTrue(verify_product_algebra(t,d))
        # Dual numbers are not a product of fields.
        self.assertIsNone(discover_product_algebra([[1,2],[2,0]]))
    def test_paired_hidden_geometry_small(self):
        n=3;t=paired_table(11);rng=random.Random(44);t=transform(t,scramble(n,rng),scramble(n,rng),scramble(2*n,rng))
        S=slices(t,2*n);full=[]
        for mask in range(1,1<<(2*n)):
            cols=[combine([v[i]for v in S],mask)for i in range(n)]
            if len(Basis(cols))==n:full.append(mask)
        c=recover_pair(t,full)
        self.assertIsNotNone(c);self.assertTrue(verify_pair(t,c));self.assertIn(c['relative_frobenius'],(1,2))
    def test_polar_coordinate_reduction(self):
        old=[(1,2,1),(1,4,1)]
        ts,m=compress(3,old,1,left_cap=16,hyperplane_cap=16)
        self.assertEqual(len(ts),1);self.assertTrue(verify_polar(3,old,ts,1))
    def test_tensor_split(self):
        n=3;d=synthesize(11)
        terms=[(a,b<<n,w)for a,b,w in d['terms']]
        recovered,m=recover_quadratic(terms,n)
        self.assertIsNotNone(recovered);self.assertEqual(recovered['rank'],6)
    def test_scratch_free_schedule(self):
        n=12;p=modulus(n);t=field_grid(p);terms=synthesize(p)['terms']
        old,base=gate_list(terms,n,n,n,optimized=False);new,opt=adaptive_gate_list(terms,n,n,n)
        self.assertTrue(verify_gate_list(old,t,n,n,n));self.assertTrue(verify_gate_list(new,t,n,n,n))
        self.assertEqual(opt['qubits'],36);self.assertEqual(opt['ccx'],42);self.assertLess(opt['operations'],base['operations'])
    def test_engine_certificate(self):
        problem=dict(kind='field_tensor',table=field_grid(7));r=GeometryEngine().field_tensor(problem['table'])
        self.assertTrue(verify_receipt(problem,r));r['terms']=[(1,1,1)];self.assertFalse(verify_receipt(problem,r))
if __name__=='__main__':unittest.main()
