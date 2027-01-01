import itertools, unittest
from fractions import Fraction
from validate_qec import css_decoder,css_census,step,css_certificate,upper

class QECChecks(unittest.TestCase):
    def test_independent_coset_decoder(self):
        # Independent binary matrix check: CSS stabilizer is the row space of H.
        rows = [sum(1<<j for j in range(7) if ((j+1)>>k)&1) for k in range(3)]
        stab={0}
        for r in rows: stab |= {x^r for x in stab}
        logical={127^x for x in stab}
        witness={}
        for w in range(128):
            syndrome=tuple((w&r).bit_count()%2 for r in rows)
            fix=[v for v in [0,*[1<<i for i in range(7)]] if
                 tuple((v&r).bit_count()%2 for r in rows)==syndrome]
            self.assertEqual(len(fix),1)
            residual=w^fix[0]
            self.assertTrue((residual in stab) ^ (residual in logical))
            witness[w]=int(residual in logical)
        for es in itertools.product(range(4),repeat=7):
            x=sum((e&1)<<j for j,e in enumerate(es))
            z=sum(((e>>1)&1)<<j for j,e in enumerate(es))
            self.assertEqual(css_decoder(es),witness[x]|2*witness[z])
    def test_exact_census(self):
        c=css_census()
        self.assertEqual(step((Fraction(1),0,0,0),c),(1,0,0,0))
        self.assertEqual(step((Fraction(1,4),)*4,c),(Fraction(1,4),)*4)
        self.assertTrue(css_certificate()["independent_block_composition"][0]["stages"][1]["joint_lt_0_05_percent"])
        self.assertFalse(css_certificate()["independent_block_composition"][1]["stages"][2]["joint_lt_0_05_percent"])
    def test_confidence(self):
        u=upper(0,200000,.05/8)
        self.assertAlmostEqual(u,1-(.05/8)**(1/200000),places=14)
        self.assertGreater(upper(22,200000,.05/8),22/200000)

if __name__=="__main__": unittest.main()
