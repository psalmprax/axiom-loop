import json, tempfile, subprocess, unittest, random, shutil
from pathlib import Path
from axiom_loop.geometry.charts import Certificate
from axiom_loop.geometry.affine_chart import Chart,rebase,orient,cost,optimize,compile_chart,compile_eager

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'docs/evidence/axiom-geo-r8'

def mul(a,b):
    v=0
    for i in range(6):
        if b>>i&1:v^=a<<i
    while v>=64:v^=67<<(v.bit_length()-7)
    return v
def inv(x):return next(y for y in range(1,64)if mul(x,y)==1)if x else 0
def eval_chart(c,x):
    bits=[1]+[(x>>i)&1 for i in range(c.n)]
    def linear(m):return sum(b for j,b in enumerate(bits)if m>>j&1)%2
    for a,b,s in c.gates:bits.append((linear(a)&linear(b))^linear(s))
    return sum(linear(m)<<i for i,m in enumerate(c.outputs))

def chart_from(p):
    d=json.loads(p.read_text())['final']
    return Chart.from_certificate(Certificate(6,tuple(map(tuple,d['gates'])),tuple(d['output_masks'])))
def literal(text,n,x,y):
    # Independent state-vector simulation of reversible classical gates.
    q=x|(y<<6)
    for line in text.splitlines():
        p=line.split();op=p[0]
        if op in ('REGISTER','APPEND_TO_REGISTER'):continue
        w=[int(a[1:]) for a in p[1:]]
        if op=='X':q^=1<<w[0]
        elif op=='CX':q^=(q>>w[0]&1)<<w[1]
        elif op=='CCX':q^=((q>>w[0]&1)&(q>>w[1]&1))<<w[2]
        else:raise ValueError(op)
    assert q<1<<n
    return q

class Geometry(unittest.TestCase):
    def test_all_three_actual_charts(self):
        for name in ['hyperplanes','hyperplanes-portfolio-wide','hyperplanes-prefer']:
            c=chart_from(E/(name+'.json'))
            self.assertEqual(len(c.gates),19)
            self.assertEqual([eval_chart(c,x)for x in range(64)],[inv(x)for x in range(64)])
    def test_hyperplane_membership_independent(self):
        from axiom_loop.geometry.charts import Basis,tables
        source=(ROOT/'docs/evidence/axiom-fleet-r7/inverse-source.txt').read_text().splitlines()
        base=Certificate(6,tuple(tuple(map(int,x.split()))for x in source[1:-1]),tuple(map(int,source[-1].split())))
        orig,targets=tables(base);B=Basis(orig);self.assertEqual(len(B),27)
        for name,h in [('hyperplanes',32768),('hyperplanes-portfolio-wide',1835008),('hyperplanes-prefer',14680064)]:
            c=chart_from(E/(name+'.json'));cert=Certificate(6,tuple((a,b)for a,b,_ in c.gates),c.outputs)
            vals,t=tables(cert);self.assertEqual(t,targets);self.assertEqual(len(Basis(vals)),26)
            for x in vals:
                r,m=B.reduce(x);self.assertEqual(r,0);self.assertEqual((m&h).bit_count()%2,0)
    def test_affine_rebase_exact(self):
        c=chart_from(E/'hyperplanes-prefer.json')
        rng=random.Random(92121)
        for _ in range(32):
            i=rng.randrange(len(c.gates));c=rebase(c,i,rng.randrange(1<<(c.n+1+i)))
        self.assertEqual([eval_chart(c,x)for x in range(64)],[inv(x)for x in range(64)])
        with self.assertRaises(ValueError):rebase(c,0,1<<(c.n+1))
        with self.assertRaises(ValueError):rebase(c,-1,0)
    def test_orientation_against_brute(self):
        import itertools
        g=((3,7,0),(5,26,0),(8,15,0),(14,22,0))
        def score(path):
            return sum((a^b).bit_count()+(c^d).bit_count() for (a,c),(b,d)in zip(((0,0),)+path,path))
        self.assertEqual(orient(g)[0], min(score(p)for p in itertools.product(*[((a,b),(b,a))for a,b,_ in g])))
    def test_lowering_full_cartesian_domain(self):
        data=json.loads((E/'prefer-review/native-review.json').read_text())['results']
        for r in data.values():
            c=r['chart'];chart=Chart(c['n'],tuple(map(tuple,c['gates'])),tuple(c['outputs']))
            for compiler in (compile_chart,compile_eager):
                text,meta=compiler(chart,False)
                for x in range(64):
                    for y in range(64):
                        self.assertEqual(literal(text,meta['total_qubits'],x,y),x|((y^inv(x))<<6))
    def test_optimizer_monotonic_and_exact(self):
        c=chart_from(E/'hyperplanes-prefer.json');out,r=optimize(c,sweeps=2,random_masks=8)
        self.assertLess(cost(out),cost(c))
        self.assertTrue(all(b<=a for a,b in r['sweeps']))
        self.assertEqual([eval_chart(out,x)for x in range(64)],[inv(x)for x in range(64)])
    @unittest.skipUnless(shutil.which('g++'),'native compiler unavailable')
    def test_native_search_and_control(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);exe=d/'search';p=d/'control.txt';out=d/'receipt.json'
            subprocess.run(['g++','-O2','-std=c++17',str(ROOT/'scripts/native/axiom_geo_hyperplane_closure.cpp'),'-o',str(exe)],check=True)
            p.write_text('2 1\n2 4\n8 16\n128\n')
            subprocess.run([str(exe),str(p),str(out),'1024','16'],check=True,capture_output=True)
            r=json.loads(out.read_text());self.assertEqual(r['final_and'],1)
            c=Chart.from_certificate(Certificate(6,tuple(map(tuple,r['final']['gates'])),tuple(r['final']['output_masks'])))
            for x in range(64):self.assertEqual(eval_chart(c,x),(x&1)*((x>>1)&1))
if __name__=='__main__':unittest.main()
