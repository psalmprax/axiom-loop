import random,unittest
from axiom_loop.quantum import reversible_designer as d
from apedp_dyn.vqc_batch_verifier import verify_reversible_synthesis

class DesignerTests(unittest.TestCase):
    def test_blind_coordinate_recovery(self):
        n=6;g=[]
        for j in range(5):
            c=[('CX',1,0),('CX',3,2)]+([('CX',4,5)] if j%2 else [('CX',5,4)])
            g+=c+[('CCX',0,2,4 if j%2 else 5)]+c[::-1]
        a=d.synthesize(n,g);self.assertEqual(a['status'],'IMPROVED');self.assertEqual(a['control_rank'],2);self.assertLess(a['selected_metrics']['weighted_cost'],a['baseline_metrics']['weighted_cost']);self.assertLess(a['selected_metrics']['ccx'],a['baseline_metrics']['ccx']);self.assertEqual(d.evaluate(n,a['selected']),d.evaluate(n,g));self.assertTrue(a['certificate']['coherent_unitary_equality'])
    def test_dirty_borrowed_wire_all_labels(self):
        for n in range(5,9):
            for k in range(3,n-1):
                g=d.monomial_toggle(n,range(k),k);out=d.evaluate(n,g)
                self.assertEqual(out,tuple(x^((1<<k) if x&((1<<k)-1)==(1<<k)-1 else 0) for x in range(1<<n)))
                self.assertTrue(verify_reversible_synthesis(n,g,g)['absolute_phase_preserved'])
        with self.assertRaises(ValueError):d.monomial_toggle(4,[0,1,2],3)
    def test_linear_bidirectional_synthesis(self):
        r=random.Random(80143)
        for n in range(2,9):
            for _ in range(10):
                g=[('CX',*r.sample(range(n),2)) for j in range(17)];f=d.evaluate(n,g);cols=[f[1<<i] for i in range(n)];self.assertEqual(d.evaluate(n,d.linear_gates(cols)),f)
    def test_noninvariant_and_optimal_controls(self):
        a=d.synthesize(5,[('CCX',0,1,2),('CCX',2,3,4)]);self.assertEqual(a['degree'],3);self.assertEqual(a['status'],'BASELINE_RETAINED');self.assertTrue(any(x['status']=='REJECTED' for x in a['attempts']))
        for g in ([],[('X',0)],[('CX',0,1)],[('CCX',0,1,2)]):
            a=d.synthesize(3,g);self.assertEqual(a['status'],'BASELINE_RETAINED')
    def test_rejection_controls(self):
        with self.assertRaises(ValueError):d.synthesize(3,[('H',0)])
        with self.assertRaises(ValueError):d.synthesize(9,[('X',0)])
        with self.assertRaises(ValueError):verify_reversible_synthesis(3,[('CCX',0,1,2)],[('CX',0,2)])
        with self.assertRaises(ValueError):d.synthesize(3,[],candidate_budget=513)

if __name__=='__main__':unittest.main()
