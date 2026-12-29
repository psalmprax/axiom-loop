import random
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts/research"))
from axiom_r39_affine_pilot import Affine

class AffinePilot(unittest.TestCase):
    def test_transport_survives_full_basis_and_reset(self):
        rng=random.Random(3992)
        for _ in range(40):
            width=6;model=Affine(width,[0,1]);states=[x for x in range(1<<width) if x&3==0]
            for j in range(40):
                code=rng.choice((17,33,34,49,80));n=(code&48)//16;qs=tuple(rng.sample(range(width),n));guard=rng.randrange(2)
                model.step((code,qs,0,None),guard)
                result=set()
                for x in states:
                    if guard:result.add(x)
                    if code in (17,33,49):
                        y=x^(1<<qs[-1]) if all(x>>q&1 for q in qs[:-1]) else x
                    elif code==34:
                        y=x^((1<<qs[0])|(1<<qs[1])) if (x>>qs[0]^x>>qs[1])&1 else x
                    else:y=x&~(1<<qs[0])
                    result.add(y)
                states=result
                for x in states:
                    self.assertTrue(all((r&(x|1<<width)).bit_count()%2==0 for r in model.rows))
    def test_project_keeps_combined_constraint(self):
        m=Affine(4,[0,1]);m.step((33,(2,0),None,None),0);m.step((33,(2,1),None,None),0)
        m.step((80,(2,),0,None),0)
        self.assertIn(3,m.rows)
if __name__=="__main__":unittest.main()
