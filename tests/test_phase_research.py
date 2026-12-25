import unittest,random
from fractions import Fraction
import numpy as np
from importlib.util import find_spec
if any(find_spec(x) is None for x in ("apedp_dyn","axiom_gtc","scientia_x")):
    raise unittest.SkipTest("phase research requires companion repositories on PYTHONPATH")
from axiom_loop.quantum.phase_native import WalshBlock,compile_blocks,evaluate_block,verify_blocks
from axiom_loop.quantum.syndrome_phase import Field
from axiom_loop.quantum.givens_gauge import gauge_words,decode_words
from axiom_loop.quantum.phase_lookup import compile_phase_lookup,decision_tree
from axiom_loop.quantum.polar_dynamics import decompose,reconstruct,polar_residual,tensor_train,decode_train
from scientia_x.phase_spectral import sparse_walsh,invert
MOD=1<<64

class PhaseResearchTests(unittest.TestCase):
    def test_integer_phase_and_borrowed_workspace(self):
        # All positive inputs of a 5-bit domain, variable depth and parity.
        blocks=[WalshBlock(1<<j,j,tuple(range(1<<j)),tuple(123456789*(k+3) for k in range(1<<j))) for j in range(5)]
        values=np.concatenate([evaluate_block(x) for x in blocks])
        self.assertEqual(verify_blocks(blocks,values,np.ones(len(values),dtype=np.uint64))['verified_inputs'],31)
        with self.assertRaises(ValueError):verify_blocks(blocks[1:],values,np.ones(len(values),dtype=np.uint64))
        for width in (6,7):
            # One-scratch mode requires a trivial singleton phase.
            bs=[WalshBlock(1,0,(0,),(MOD,))]+blocks[1:] if width==6 else blocks
            values=np.concatenate([evaluate_block(x) for x in bs])
            gates=compile_blocks(bs,5,width)
            for x in range(1,32):
                state=x;phi=0
                for line in gates:
                    w=line.split();op=w[0]
                    if op in ('REGISTER','APPEND_TO_REGISTER'):continue
                    q=[int(s[1:]) for s in w[1:] if s.startswith('q')]
                    if op=='Z_POW':
                        if state>>q[0]&1:phi+=int(Fraction(w[2])*(1<<63))
                    elif op=='X' or all(state>>a&1 for a in q[:-1]):state^=1<<q[-1]
                self.assertEqual(state,x);self.assertEqual(phi%MOD,int(values[x-1]))
    def test_spectral_search(self):
        x=1/np.sqrt(32+np.arange(32));t=x*2**-12
        m,c,_=sparse_walsh(x,t)
        self.assertLessEqual(np.max(abs(invert(m,c,32)-x)/t),1)
    def test_syndrome_field(self):
        F=Field([1,2,4,3,6,7,5]);dual=F.mask_dual();r=np.random.default_rng(411)
        x=r.integers(0,8,size=(11,7))
        self.assertTrue(np.array_equal(F.fft(F.fft(x,1),-1),x))
        for _ in range(100):
            pos=r.choice(7,2,replace=False);vals=r.integers(1,8,size=2)
            s=np.bitwise_xor.reduce(F.mul(vals[None,:],F.anti[np.arange(1,5)[:,None]*pos[None,:]%7]),axis=1)
            mask=r.integers(0,8,size=7)
            self.assertEqual(F.phase(s,mask,dual=dual),sum(int(x).bit_count() for x in vals&mask[pos])&1)
    def test_lookup_tree(self):
        tb={0:0,1:5,3:1,5:4,6:5,7:3}
        _,_,tree=decision_tree(tb,3)
        for x,p in tb.items():
            t=tree
            while t[0]=='split':t=t[3] if x>>t[1]&1 else t[2]
            self.assertEqual(t[1],p)
        self.assertTrue(compile_phase_lookup(tb,1,3,3)[0])
    def test_gauge(self):
        r=np.random.default_rng(44);w=r.integers(0,128,size=(64,5));edges=np.array([[0,1],[0,2],[1,3],[2,4],[1,5]])
        a,s=gauge_words(w,edges,7)
        self.assertLess(abs(decode_words(a,edges,7)-decode_words(w,edges,7)*(1-2*s[:,None])).max(),1e-14)
    def test_polar_and_tensor(self):
        def wave(x,t):return np.exp(-x*x/(2*(1+1j*t)))/np.sqrt(1+1j*t)
        x=np.linspace(-3,3,257);z=wave(x,.4);r,s,_=decompose(z)
        self.assertLess(abs(reconstruct(r,s)-z).max(),1e-14)
        a=polar_residual(x,.4,wave);b=polar_residual(np.linspace(-3,3,513),.4,wave)
        self.assertLess(b['hj_max'],a['hj_max']*.4)
        vals=1/np.sqrt(128+np.arange(128));ts=tensor_train(vals,4)
        self.assertLess(np.max(abs(decode_train(ts)-vals)/vals),2**-24)
if __name__=='__main__':unittest.main()
