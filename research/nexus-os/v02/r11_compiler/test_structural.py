"""Fresh independent structural semantic controls, not benchmark wins."""
import random
import unittest
import structural as s


class StructuralTests(unittest.TestCase):
    def test_exact_random_forms(self):
        rng=random.Random(822183);checked=0
        ar={'X':1,'Y':1,'Z':1,'S':1,'SDG':1,'T':1,'TDG':1,'CX':2,'CZ':2,'SWAP':2,'CCX':3,'CCZ':3}
        for rep in range(160):
            n=2+rep%5;alphabet=[k for k,v in ar.items() if v<=n]
            g=tuple((op,*rng.sample(range(n),ar[op])) for op in [rng.choice(alphabet) for _ in range(rng.randrange(3,14))])
            for result in s.local_forms(n,g):
                self.assertEqual(s.table(n,result),s.table(n,g));checked+=1
        self.assertGreater(checked,50)

    def test_global_phase(self):
        g=(('X',0),('Z',0),('X',0))
        self.assertNotEqual(s.table(1,g),s.table(1,(('Z',0),)))
        for v in range(8):
            w=s.phase_gates([v,v],1)
            self.assertEqual(s.table(1,w),((0,1),(v,v)))

    def test_triangular_and_affine(self):
        g=(('CCX',0,1,2),('CX',0,1),('CCX',0,1,2))
        perm,phase=s.table(3,g)
        self.assertEqual(phase,(0,)*8)
        f=s.triangular_word(perm,3)
        self.assertIsNotNone(f);self.assertEqual(s.table(3,f)[0],perm)
        self.assertLessEqual(len(f),len(g))
        p=s.table(4,(('SWAP',0,2),('X',1),('CX',3,2)))[0]
        self.assertTrue(all(s.table(4,v)[0]==p for v in s.affine_words(p,4)))

    def test_nonlinear_phase_conjugation(self):
        g=(('CCX',0,1,2),('Z',2),('CCX',0,1,2))
        candidates=s.local_forms(3,g)
        self.assertTrue(any(s.dominates_proxy(c,g) and sum(x[0]=='CCX' for x in c)==0 for c in candidates))

    def test_unsupported_phase(self):
        self.assertIsNone(s.phase_gates((0,0,0,1),2))
        with self.assertRaises(ValueError):s.table(1,(('H',0),))

if __name__=='__main__':unittest.main()
