import json,unittest,random,re
from pathlib import Path
from axiom_loop.geometry.affine_chart import Chart
from axiom_loop.geometry.live_quotient import (compile_quotient,Refusal,factor_quadratic,align_controls,align_joint,cleanup_chart,functions,one_product)
from axiom_loop.geometry.frontier_order import solve,remap
from axiom_loop.geometry.charts import Basis,Certificate,truth,combine
ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'docs/evidence/axiom-geo-r8'

def mul(a,b):
    v=0
    for i in range(6):
        if b>>i&1:v^=a<<i
    while v>=64:v^=67<<(v.bit_length()-7)
    return v
def inv(x):return next(y for y in range(1,64)if mul(x,y)==1)if x else 0
def chart(label):
    r=json.loads((E/'joint-review/joint-review.json').read_text())[label]['chart']
    return Chart(r['n'],tuple(map(tuple,r['gates'])),tuple(r['outputs']))
def check(text,width):
    """Independent literal exhaustive 64-input + 64 dirty-output bit replay.
    Each HMR phase coefficient is kept symbolically as a truth vector.
    """
    size=4096;one=(1<<size)-1
    v=[sum((x>>j&1)<<x for x in range(size))for j in range(12)]+[0]*(width-12)
    start=v[:];phase={}
    for line in text.splitlines():
        p=line.split();op=p[0]
        if op in('APPEND_TO_REGISTER','REGISTER'):continue
        def q(i):return int(p[i][1:])
        if op=='X':v[q(1)]^=one
        elif op=='CX':v[q(2)]^=v[q(1)]
        elif op=='CCX':v[q(3)]^=v[q(1)]&v[q(2)]
        elif op=='HMR':
            assert p[2]not in phase;phase[p[2]]=v[q(1)];v[q(1)]=0
        elif op=='CZ':phase[p[4]]^=v[q(1)]&v[q(2)]
        else:raise ValueError(op)
    assert not any(phase.values())
    assert v[:6]==start[:6] and not any(v[12:])
    for j in range(6):
        t=sum((inv(x&63)>>j&1)<<x for x in range(size))
        assert v[6+j]==start[6+j]^t
    return len(phase)
class T(unittest.TestCase):
    def test_quadratic_factorization(self):
        rng=random.Random(822)
        for n in range(2,8):
            for _ in range(32):
                ps=[(rng.randrange(1<<n),rng.randrange(1<<n))for _ in range(10)];lin=rng.randrange(1<<n)
                out,l=factor_quadratic(ps,lin)
                self.assertLessEqual(len(out),(n-1)//2)
                for x in range(1,1<<n,2):
                    def ev(ps,m):return ((x&m).bit_count()+sum(((a&x).bit_count()%2)*((b&x).bit_count()%2)for a,b in ps))%2
                    self.assertEqual(ev(ps,lin),ev(out,l))
    def test_control_alignment(self):
        rng=random.Random(902)
        for _ in range(128):
            a,b=(rng.randrange(1,128)for _ in range(2))
            if len(Basis([a&~1,b&~1]))<2:continue
            p,q,ops=align_controls(a,b,[None,0,1,2,3,4,5])
            for x in range(64):
                y=x
                for l in ops:
                    t=l.split();w=[int(j[1:])for j in t[1:]]
                    if t[0]=='X':y^=1<<w[0]
                    else:y^=(y>>w[0]&1)<<w[1]
                z=(x<<1)|1
                self.assertEqual(y>>p&1,(a&z).bit_count()%2)
                self.assertEqual(y>>q&1,(b&z).bit_count()%2)
    def test_joint_alignment(self):
        pairs=[(6,12),(18,48),(64,128)]
        ans=align_joint(pairs,[None,0,1,2,3,4,5,6]);self.assertIsNotNone(ans)
        pp,ops=ans
        for x in range(128):
            y=x
            for l in ops:
                t=l.split();w=[int(j[1:])for j in t[1:]]
                if t[0]=='X':y^=1<<w[0]
                else:y^=(y>>w[0]&1)<<w[1]
            self.assertEqual([(y>>p&1,y>>q&1)for p,q in pp],
                [((a&((x<<1)|1)).bit_count()%2,(b&((x<<1)|1)).bit_count()%2)for a,b in pairs])
    def test_actual_chart_dynamic(self):
        for label in ('baseline20','hyperplanes-prefer'):
            c=chart(label)
            t,d=compile_quotient(c,max_products=64,limit=32)
            self.assertEqual(d['toffoli_like'],len(c.gates))
            self.assertLess(d['total_qubits'],26)
            self.assertEqual(check(t,d['total_qubits']),d['measurement_bits'])
            self.assertGreater(d['counts']['overwrite'],0)
            self.assertGreater(d['counts']['mixed_retirement'],0)
            with self.assertRaises(AssertionError):check(t+'X q6\n',d['total_qubits'])
            # Dropping a conditional phase gate must fail.
            lines=t.splitlines();j=next(i for i,s in enumerate(lines)if s.startswith('CZ '))
            with self.assertRaises(AssertionError):check('\n'.join(lines[:j]+lines[j+1:]),d['total_qubits'])
    def test_alternative_product_exact_kernel(self):
        v=truth(6);goal=(v[1]^v[2])&(v[3]^v[4])
        ps,l=one_product(v,goal,[],96);self.assertEqual(len(ps),1)
        self.assertEqual((combine(v,ps[0][0])&combine(v,ps[0][1]))^combine(v,l),goal)
        self.assertIsNone(one_product(v,v[1]&v[2]&v[3],[],96))
    def test_quadratic_closure_not_single_and(self):
        v=truth(6);g=(v[1]&v[2])^(v[3]&v[4]);k=v+[g]
        out,gates=cleanup_chart(k,6,64)
        self.assertEqual(len(out),len(k));self.assertEqual(len(gates),1)
        prod=0
        for a,b in gates[0]:prod^=combine(v,a)&combine(v,b)
        self.assertEqual(prod,out[-1])
        self.assertEqual(len(factor_quadratic(gates[0])[0]),2)
    def test_topological_rank_and_remap(self):
        c=chart('baseline20');v,r=solve(c)
        self.assertLessEqual(r['peak_forward_rank'],r['original_peak'])
        old,fo=functions(c);new,fn=functions(v)
        def output(c,vs):
            from axiom_loop.geometry.charts import combine
            return [combine(vs,m)for m in c.outputs]
        self.assertEqual(output(c,old),output(v,new))
        with self.assertRaises(ValueError):remap(c,list(reversed(range(len(c.gates)))))
    def test_phase_budget_refusal(self):
        with self.assertRaises(Refusal):compile_quotient(chart('baseline20'),phase_budget=0)
if __name__=='__main__':unittest.main()
