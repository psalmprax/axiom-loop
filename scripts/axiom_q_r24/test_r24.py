import unittest,sys
import numpy as np
from scientia_x.restricted_anf import solve
from axiom_loop.quantum.mask_phase import compile_terms
from apedp_dyn.phase_mask_certificate import lower_parity
from apedp_dyn.phase_contract import certify_phase
from axiom_gtc.frame_search import optimize_frame
from axiom_loop.quantum.shared_phase import compile_shared
from axiom_loop.quantum.phase_native import WalshBlock,compile_blocks
from axiom_loop.quantum.checkpoint_support import compile_checkpoint
from apedp_dyn.pivot_certificate import lower_macros
from axiom_loop.quantum.block_remainder import low_product,block_remainder
from axiom_loop.quantum.syndrome_phase import Field
from dqi_affine import legal_table
from dqi.verify_submission_dqi import FieldTables
import kickmix as km
class Tests(unittest.TestCase):
 def test_anf_exact_and_corruption(self):
    tab=legal_table(2,2);terms,ranks=solve(tab,4);self.assertEqual(ranks[-1],len(tab))
    lines,res=compile_terms(terms,4,6,2,2,3)
    lower,_=lower_parity(lines,6,10);self.assertEqual(res['qubits'],4)
    self.assertTrue(certify_phase(lower,4,6,tab)['status'].startswith('EXACT'))
    idx=next(i for i,s in enumerate(lines) if s.startswith('BIT_INVERT'))
    lines.pop(idx);lower,_=lower_parity(lines,6,10)
    self.assertEqual(certify_phase(lower,4,6,tab)['status'],'REJECT_COUNTEREXAMPLE')
 def test_parity_rejects_noninput(self):
    with self.assertRaises(ValueError):lower_parity(['BIT_STORE0 b9','BIT_INVERT b9 if b7','Z q0 if b9'],6,9)
 def test_anf_budget(self):
    with self.assertRaises(ValueError):solve({0:0},20)
 def test_phase_shared_exact(self):
    blocks=[WalshBlock(0,1,(0,1),(200,300)),WalshBlock(2,1,(0,1),(400,500))]
    sims=[]
    for compiler in (compile_blocks,compile_shared):
        c=km.Circuit('\n'.join(compiler(blocks,2,3))+'\n')
        sim=km.Simulator(batch_size=4,seed=1);sim.write_across_shots(km.array([km.q(i) for i in range(2)]),np.array([[0,1,0,1],[0,0,1,1]],dtype=bool));sim.do(c)
        sims.append([sim.read_shot_phase(i) for i in range(4)])
        self.assertFalse(sim.read_across_shots(km.array([km.q(2)])).any())
    self.assertEqual(sims[0],sims[1])
 def test_frame(self):
    rng=np.random.default_rng(42);a=rng.normal(size=(6,2));theta=np.linspace(0,np.pi,128,endpoint=False);v=np.stack((np.cos(theta),np.sin(theta)))
    gain,q=optimize_frame(a,v);np.testing.assert_allclose(q@q.T,np.eye(2),atol=1e-8);self.assertGreaterEqual(gain,-1e-8)
    np.testing.assert_allclose(a@a.T,(a@q)@(a@q).T,atol=1e-8)
 def test_checkpoint_exact_and_corruption(self):
    b,n=3,4;T=FieldTables(km.GF2Field(b));tab=legal_table(b,n);lines,r=compile_checkpoint(T,b,n,7)
    lower,_=lower_macros(lines,r['macros'],21)
    self.assertEqual(r['qubits'],16)
    self.assertTrue(certify_phase(lower,12,21,tab)['status'].startswith('EXACT'))
    i=next(i for i,s in enumerate(lower) if s.startswith('HMR'))
    lower.pop(i+1);self.assertEqual(certify_phase(lower,12,21,tab)['status'],'REJECT_COUNTEREXAMPLE')
 def test_block_remainder(self):
    F=Field(FieldTables(km.GF2Field(4)).antilog);rng=np.random.default_rng(2)
    for L in range(1,12):
        P=np.append(rng.integers(0,16,L),1);c=rng.integers(0,16,63)
        np.testing.assert_equal(block_remainder(F,c,P),F.remainder(c,P))
if __name__=='__main__':unittest.main()
