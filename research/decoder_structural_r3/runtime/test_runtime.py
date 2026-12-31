import unittest,random
import numpy as np
from heisenberg import *
from compile_recoder import compile_mul_dag
from resource_interface import Request,Runtime
from axiom_gtc.exact_frame_simulator import ExactFrameSimulator,FactoredFrameSimulator

class TestRuntime(unittest.TestCase):
    def factory(self,n):return FactoredFrameSimulator(n,max_support=65536,max_total_support=65536)
    def test_commuting(self):
        gs=[("H",q)for q in range(12)]+[("T",q)for q in range(12)]
        a,r=evaluate_batch(12,gs,[(0,1)],self.factory)
        self.assertEqual(a,[CZERO]);self.assertEqual(r["actual_nonlinear_expansions"],0)
        self.assertEqual(r["route"],"heisenberg")
    def test_branch_phase(self):
        gs=[("H",0),("T",0),("CCZ",0,1,2),("H",0)]
        a,r=evaluate_one(3,gs,(0,1));self.assertEqual(a,Cyclo((0,1,0,-1),1))
        self.assertEqual(a,ExactFrameSimulator(3).run(gs).pauli_expectation(0,1))
    def test_full_batch_fallback(self):
        gs=[("H",q)for q in range(8)]+[("T",q)for q in range(8)]
        a,r=evaluate_batch(8,gs,[(1<<q,0)for q in range(8)],self.factory)
        self.assertEqual(r["route"],"forward")
        self.assertEqual(a,[Cyclo((0,1,0,-1),1)]*8)
    def test_overflow_fallback(self):
        gs=[("H",0),("T",0)]+[("T",q)for q in range(1,8)]
        a,r=evaluate_batch(8,gs,[(1,0)],self.factory,term_budget=1)
        self.assertEqual(r["route"],"forward_after_budget")
        self.assertGreaterEqual(r["discarded_nonlinear_work"],1)
        self.assertEqual(a,[Cyclo((0,1,0,-1),1)])
    def test_bad_input(self):
        for bad in ([("H",True)],[("H",8)],[("CX",0,0)],[("M",0)],[([1],0)]):
            with self.assertRaises(ValueError):evaluate_batch(8,bad,[(1,0)],self.factory)
        with self.assertRaises(ValueError):evaluate_batch(8,[],[(1<<8,0)],self.factory)
    def test_resource_lease_and_backend(self):
        rt=Runtime(total_terms=8,total_work=128,total_forward_support=16)
        base=dict(n=3,gates=[["H",0],["T",0],["T",1]],queries=[[1,0]],max_terms=4,max_term_visits=32,max_forward_support=8,max_forward_total_support=8)
        req=Request(backend="cpu-exact",**base)
        base["gates"][0][1]=2
        a,r=rt.execute(req);self.assertEqual(a,[Cyclo((0,1,0,-1),1)])
        self.assertEqual(rt.metrics()["reserved"],[0,0,0])
        with self.assertRaises(ValueError):rt.execute(Request(backend="gpu-exact",**base))
        base["max_terms"]=9
        with self.assertRaises(OverflowError):rt.execute(Request(backend="cpu-exact",**base))
        self.assertEqual(rt.metrics()["reserved"],[0,0,0])
    def test_failed_forward_releases(self):
        rt=Runtime(total_terms=16,total_work=64,total_forward_support=8)
        req=Request("cpu-exact",3,(("H",0),("T",0),("CCX",0,1,2)),((7,0),),max_terms=8,max_term_visits=32,max_forward_support=1,max_forward_total_support=3)
        with self.assertRaises(ValueError):rt.execute(req)
        self.assertEqual(rt.metrics()["reserved"],[0,0,0])
    def test_recoder_numerical_sequence(self):
        from compile_recoder import sequence
        rng=np.random.default_rng(42);k=rng.random((6,8,8,8));k/=k.sum(-1,keepdims=True)
        a,r=compile_mul_dag(k)
        self.assertEqual(r["baseline_probability_contractions"],540);self.assertEqual(r["dag_probability_contractions"],86)
        for style,M in a.items():
            for i,j in product(range(8),repeat=2):
                start,steps=sequence(style,i,j);p=np.eye(8)[start].copy()
                for op,u in steps:
                    mat=k[4,:,u,:] if op=="add"else k[4,np.arange(8),np.arange(8),:] if op=="double"else k[5,0,:,:]
                    p=p@mat
                self.assertTrue(np.array_equal(p,M[0,i,j]))
        broken=k.copy();broken[0,0,0,0]=-1
        with self.assertRaises(ValueError):compile_mul_dag(broken)

if __name__=="__main__":unittest.main()
