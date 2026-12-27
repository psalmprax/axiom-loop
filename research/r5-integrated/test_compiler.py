import unittest
from monomial_compiler import *
from oracle import run,phase,mul
class Cases(unittest.TestCase):
    def test_global(self):
        c=[('Y',0),('X',0)]
        r=compile_against_r4(1,c)
        self.assertEqual(action(1,c),action(1,r['gates'],r['global_phase']))
    def test_phase_permutation(self):
        c=[('CX',0,1),('T',1),('CX',0,1),('CX',0,1),('S',1),('CX',0,1),('CCX',0,1,2),('X',1)]
        r=compile_against_r4(3,c)
        self.assertEqual(action(3,c),action(3,r['gates'],r['global_phase']))
        self.assertTrue(all(r['selected'][k]<=r['baseline'][k] for k in r['baseline']))
    def test_barriers(self):
        c=[('H',0),('CX',0,1),('Y',1),('X',1),('H',1),('SWAP',0,1)]
        r=compile_against_r4(2,c)
        for initial in range(4):
            a,d=run(2,c,initial);b,e=run(2,r['gates'],initial)
            self.assertEqual([tuple(v<<e for v in x) for x in a],[tuple(v<<d for v in mul(x,phase(r['global_phase']))) for x in b])
    def test_unsupported(self):
        c=[('CCX',0,1,2),('T',2),('CCX',0,1,2)]
        r=compile_circuit(3,c)
        self.assertEqual(action(3,c),action(3,r['gates'],r['global_phase']))
        self.assertEqual(r['blocks'][0]['status'],'phase-domain-fallback')
    def test_invalid(self):
        for c in [[('T',3)],[('CX',1,1)],[('MEASURE',0)]]:
            with self.assertRaises(ValueError):compile_circuit(2,c)
    def test_big_cached(self):
        g=[]
        for i in range(0,128,2):g.extend([('H',i),('CX',i,i+1),('T',i+1),('T',i+1),('CX',i,i+1)])
        r=compile_against_r4(128,g);self.assertEqual(r['n'],128);self.assertTrue(any(b['cache_hit'] for b in r['blocks']))
if __name__=='__main__':unittest.main()
