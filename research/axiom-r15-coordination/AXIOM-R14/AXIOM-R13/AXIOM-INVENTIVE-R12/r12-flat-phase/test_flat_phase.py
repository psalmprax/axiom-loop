import unittest,random
from flat_phase import all_flats,flat_cancel,sampled_flats,phase_from_gates,optimize,_poly
from constants_phase import evaluate
from scientia_x.quantum_sparse_phase import _route

class FlatPhaseTests(unittest.TestCase):
    def test_exact_affine_identities(self):
        for n in range(2,5):
            for d,F in all_flats(n):
                base=1<<(4-d)
                for x in range(1<<n):
                    self.assertEqual(base*sum((m&x).bit_count()&1 for m in F)%8,0)
    def test_constructed_cancellation(self):
        p={m:1 for m in range(1,13)}
        q,trace,_=flat_cancel(4,p,steps=4)
        self.assertEqual(len(q),3);self.assertEqual(_poly(4,p),_poly(4,q))
        self.assertTrue(trace)
        g,_=_route(4,q.items(),2000000,2000000)
        self.assertEqual(phase_from_gates(4,g),q)
        for x in range(16):
            self.assertEqual(evaluate(g,x),(x,sum(c*((m&x).bit_count()&1) for m,c in p.items())%8))
    def test_large_symbolic_identity(self):
        rng=random.Random(44);n=64
        masks=[rng.getrandbits(n) for _ in range(24)]
        for d,F in sampled_flats(n,dict.fromkeys(masks,1),100,991):
            self.assertEqual(_poly(n,{m:1<<(4-d) for m in F if m}),{})
    def test_outside_weighted_preserved(self):
        q=optimize(4,table=[1 if x==15 else 0 for x in range(16)],flat_budget=20)
        self.assertEqual(q['status'],'outside_weighted_parity_hierarchy')
        self.assertEqual(q['method'],'R11_incumbent')
    def test_actual_weighted_candidate_exact(self):
        table=[sum((x&m).bit_count()&1 for m in range(1,13))%8 for x in range(16)]
        q=optimize(4,table=table,flat_budget=500)
        self.assertTrue(q['certificate']['verified'])
        for x,e in enumerate(table):self.assertEqual(evaluate(q['gates'],x,q['global_phase']),(x,e))

if __name__=='__main__':unittest.main()
