import json,unittest
from normalized import *
class TestNormalized(unittest.TestCase):
    def test_exact_refinement(self):
        r=normalized()
        self.assertEqual(r,json.loads((Path(__file__).parent/'normalized-receipt.json').read_text()))
        self.assertTrue(r['passed'])
        self.assertLess(frac(r['joint_selected_lane_upper']),frac(r['prior_lane_joint_upper']))
    def test_exceptional_count(self):
        rng=random.Random(517)
        for _ in range(20):
            xs=rng.sample(range(1,512),14)
            s=0
            for x in xs:s^=x
            self.assertLessEqual(sum((s^x)==0 for x in range(1,512) if x not in xs),1)
if __name__=='__main__':unittest.main()
