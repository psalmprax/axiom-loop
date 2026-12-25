import unittest,itertools
from types import SimpleNamespace
from importlib.util import find_spec
if any(find_spec(x) is None for x in ('scientia_x','apedp_dyn')):
    raise unittest.SkipTest('proof research requires companion repositories on PYTHONPATH')
from scientia_x.affine_conjecture import discover
from axiom_loop.quantum.proof_phase import compile_affine
from axiom_loop.quantum.support_phase import compile_support
from apedp_dyn.phase_contract import certify_phase
from apedp_dyn.pivot_certificate import lower_macros

def fixture(n):
    anti=[1,2,4,3,6,7,5];log=[0]+[anti.index(i) for i in range(1,8)]
    F=SimpleNamespace(order=7,degree=3,antilog=anti,log=log);tab={0:0}
    for w in range(1,n//2+1):
        for js in itertools.combinations(range(7),w):
            for vals in itertools.product(range(1,8),repeat=w):
                s=[0]*n
                for j,v in zip(js,vals):
                    for i in range(n):s[i]^=anti[(log[v]+j*(i+1))%7]
                x=sum(v<<(3*i) for i,v in enumerate(s));y=sum(v<<(3*j) for j,v in zip(js,vals));assert x not in tab
                tab[x]=y
    return F,tab

class ProofPhaseTests(unittest.TestCase):
    def test_affine_integration(self):
        F,t=fixture(2);tree,_=discover(t,6,trials=8);lines,m=compile_affine(tree,3,2,7)
        self.assertLess(m['toffoli_like'],48);self.assertTrue(certify_phase(lines,6,21,t)['status'].startswith('EXACT'))
    def test_three_support_strategies(self):
        F,t=fixture(4)
        for mode in ('chain','borrowed','pivot'):
            lines,rep=compile_support(F,3,4,7,mode=mode)
            lowered,p=lower_macros(lines,rep['macros'],21)
            self.assertTrue(certify_phase(lowered,12,21,t)['status'].startswith('EXACT'))
            if mode=='pivot':
                self.assertEqual(rep['qubits'],19)
                self.assertLess(rep['expected_toffoli'],161)
    def test_guard(self):
        F,_=fixture(2)
        with self.assertRaises(ValueError):compile_support(F,3,4,7,max_supports=1)
if __name__=='__main__':unittest.main()
