import copy, json, random, unittest
from axiom_gtc.omega_virtual_coordinate import compile_virtual, Unsupported
from apedp_dyn.omega_virtual_certificate import verify_virtual

def g(o,*q,b=None,h=None):return o,q,b,h

class VirtualCoordinateTests(unittest.TestCase):
    def test_synthetic_exact_reduction(self):
        ops=[g('CCX',0,1,2),g('CX',2,3),g('CZ',2,1),g('CCX',0,1,2)]
        r=compile_virtual(4,2,[0],ops,require_affine_exit=True)
        self.assertEqual(r['width'],3)
        self.assertEqual(r['final'],[0])
        self.assertEqual(sum(o=='CCX' for o,*_ in r['operations']),1)
        self.assertGreater(verify_virtual(4,[0],ops,r)['nonlinear_relation_steps'],0)
        self.assertEqual(verify_virtual(4,[0],json.loads(json.dumps(ops)),json.loads(json.dumps(r)))['status'],'EXACT_ON_ENTRY_RELATION')
    def test_phase_mutation(self):
        ops=[g('CCX',0,1,2),g('Z',2)]
        r=compile_virtual(3,2,[],ops)
        self.assertEqual(r['operations'],[g('CZ',0,1)])
        r['operations'][0]=g('Z',0)
        with self.assertRaises(ValueError):verify_virtual(3,[],ops,r)
    def test_guard_and_measurement(self):
        ops=[g('PUSH_CONDITION',h=7),g('CX',0,3),g('Z',2),g('POP_CONDITION'),g('HMR',3,b=5)]
        r=compile_virtual(4,2,[1],ops)
        verify_virtual(4,[1],ops,r)
        bad=copy.deepcopy(r);bad['operations'][2]=g('Z',0,h=8)
        with self.assertRaises(ValueError):verify_virtual(4,[1],ops,bad)
        for ops in ([g('HMR',0,b=5)],[g('X',0,h=7)],[g('X',2,h=7)]):
            with self.assertRaises(Unsupported):compile_virtual(4,2,[1],ops)
    def test_reject_malformed(self):
        for op in [g('CX',0),g('HMR',0),g('POP_CONDITION',h=1),g('X',0,b=1),g('CX',0,0)]:
            with self.assertRaises(ValueError):compile_virtual(3,2,[],[op])
        ops=[g('X',0)]
        r=compile_virtual(3,2,[],ops)
        for key,bad in [('omitted',-1),('final',[8]),('operations',[g('X',-1)]),('trace',[(1,[8])])]:
            u=copy.deepcopy(r);u[key]=bad
            with self.assertRaises(ValueError):verify_virtual(3,[],ops,u)
    def test_exit_and_caps(self):
        with self.assertRaises(Unsupported):compile_virtual(3,2,[],[g('CCX',0,1,2)],require_affine_exit=True)
        with self.assertRaises(Unsupported):compile_virtual(3,2,[],[g('CCX',0,1,2)],max_degree=1)
    def test_random_basis_panel(self):
        rng=random.Random(652911);admitted=0
        def sim(x,ops):
            p=0
            for o,q,_,_ in ops:
                prod=1
                for k in q[:-1] if o in ('X','CX','CCX') else q:prod&=x>>k&1
                if o in ('X','CX','CCX'):x^=prod<<q[-1]
                else:p^=prod
            return x,p
        def ev(m,x):return sum(x&m0==m0 for m0 in m)%2
        for _ in range(120):
            n=5;u=rng.randrange(n);keep=[q for q in range(n) if q!=u]
            initial=[1<<rng.choice(keep)]
            ops=[g(rng.choice(('CCX','CCZ')),*rng.sample(range(n),3)) for _ in range(7)]
            try:r=compile_virtual(n,u,initial,ops)
            except Unsupported:continue
            verify_virtual(n,initial,ops,r);admitted+=1
            for x in range(1<<(n-1)):
                z=sum((x>>i&1)<<q for i,q in enumerate(keep));z|=ev(initial,z)<<u
                want,p=sim(z,ops);y,p2=sim(x,r['operations'])
                got=sum((y>>i&1)<<q for i,q in enumerate(keep));got|=ev(r['final'],got)<<u
                self.assertEqual((got,p2),(want,p))
        self.assertGreater(admitted,10)
if __name__=='__main__':unittest.main()
