import unittest,json
from pathlib import Path
from bilinear import *
from symmetric import *
from fixed_span import main as fixed
from actual_span import main as actual
from verify_live import main as live,verify_anf

class Tests(unittest.TestCase):
    def test_exact_small(self):
        for n,r in ((2,3),(3,6),(4,9)):
            x,_,rank=exact_small(n)
            self.assertEqual(len(x),r);self.assertEqual(rank,r)
            self.assertTrue(verify_tensor(n,x))
    def test_arbitrary_dirty_target(self):
        n=3;terms=tensor(n,"hybrid");order=greedy_frames(n,terms);g=emit(n,terms,order)
        self.assertTrue(verify_schedule(n,terms,order,g))
        for state in range(1<<(4*n-1)):
            a=state&7;b=(state>>3)&7;z=state>>6;prod=0
            for i in bits(a):prod^=b<<i
            self.assertEqual(simulate(g,state),(state&63)|((z^prod)<<6))
    def test_mutation(self):
        n=4;terms=tensor(n,"hybrid");order=greedy_frames(n,terms);g=emit(n,terms,order)
        self.assertTrue(verify_tensor(n,terms))
        self.assertFalse(verify_tensor(n,terms[:-1]))
        self.assertFalse(verify_schedule(n,terms,order,g[:-1]))
        self.assertFalse(verify_anf(tuple((33 if o=="cx" else 49,*q)for o,*q in g[:-1]),n,None))
    def test_source_span(self):
        r=fixed();self.assertEqual(r["minimum_fixed_span_rank"],42)
        self.assertEqual(r["rank_one_in_span"],49)
        self.assertEqual(r["rank_minimizers"],823543)
        a=actual();self.assertEqual(a["rank_one_in_span"],49);self.assertEqual(a["minimum_fixed_span_rank"],42)
    def test_actual_plan(self):
        p=Path(__file__).parent
        r=live(p/"selected-plan.txt")
        self.assertTrue(r["exact_anf"])
        self.assertEqual(r["old_ccx"],r["new_ccx"])
        self.assertLess(r["new_cx"],r["old_cx"])
        self.assertEqual(r["omitted_gate_controls_refused"],r["omitted_gate_controls_total"])
if __name__=="__main__":unittest.main()
