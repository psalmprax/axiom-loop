import random
import unittest
from axiom_loop.quantum.controlled_affine import synth,valid

def run(gates, value):
    for op, q in gates:
        if op == 'X':
            value ^= 1 << q[0]
        elif op == 'CX':
            if value >> q[0] & 1:
                value ^= 1 << q[1]
        elif op == 'CCX':
            if value >> q[0] & value >> q[1] & 1:
                value ^= 1 << q[2]
        elif op == 'SWAP' or op == 'CSWAP':
            if op == 'SWAP' or value >> q[0] & 1:
                a,b=q[-2:]
                if (value>>a ^ value>>b)&1:
                    value ^= (1<<a)|(1<<b)
        else:
            raise ValueError(op)
    return value

class ControlledAffineTests(unittest.TestCase):
    def assert_exact(self, gates, control, width):
        self.assertTrue(all(valid(g,control) for g in gates))
        candidate,ranks=synth(gates,control,width)
        self.assertTrue(all(run(gates,x)==run(candidate,x) for x in range(1<<width)))
        self.assertEqual(sum(op=='CCX' for op,q in candidate),len(ranks))
        return candidate
    def test_share_one_product(self):
        gates=[('CCX',(0,1,2)),('CCX',(0,1,3))]
        candidate=self.assert_exact(gates,0,4)
        self.assertEqual(sum(op=='CCX' for op,q in candidate),1)
    def test_invalid_blocks_rejected(self):
        for gates in [[('H',(1,))],[('CCX',(1,2,3))],[('CX',(2,0))],
                      [('CCX',(0,1,1))],[('X',(4,))]]:
            with self.assertRaises(ValueError):
                synth(gates,0,4)
    def test_random(self):
        rng=random.Random(9217)
        for width in range(3,8):
            for _ in range(50):
                c=rng.randrange(width)
                wires=[x for x in range(width) if x!=c]
                gates=[]
                for _ in range(rng.randrange(1,30)):
                    a,b=rng.sample(wires,2)
                    gates.append(rng.choice([('X',(a,)),('CX',(c,a)),('CX',(a,b)),('SWAP',(a,b)),('CCX',(c,a,b)),('CSWAP',(c,a,b))]))
                self.assert_exact(gates,c,width)
if __name__=='__main__':unittest.main()
