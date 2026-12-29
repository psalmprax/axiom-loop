import itertools
from pathlib import Path
import random
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/research"))
from axiom_r39_critical_cover import critical,min_touch_cover

class CriticalCover(unittest.TestCase):
    def test_exact_weighted_cover_against_exhaustive_subsets(self):
        rng=random.Random(39781)
        for _ in range(120):
            L=[(j,a:=rng.randrange(0,8),rng.randrange(a+1,10),"ZERO") for j in range(rng.randrange(3,10))]
            F=[(100+j,a:=rng.randrange(0,8),rng.randrange(a+1,10)) for j in range(rng.randrange(0,3))]
            counts=[sum(a<=t<b for _,a,b,_ in L)-sum(a<=t<b for _,a,b in F) for t in range(10)]
            cap=max(counts)-1
            if cap<0:continue
            T=[(rng.randrange(1,30),1,0,0,0,0,0,33,80) for _ in L]
            crit={t for t,v in enumerate(counts) if v>cap}
            choices=[]
            for n in range(len(L)+1):
                for sub in itertools.combinations(range(len(L)),n):
                    if all(any(L[i][1]<=t<L[i][2] for i in sub) for t in crit):choices.append((n,sum(T[i][0] for i in sub)))
            want=min(choices);touch=min(choices,key=lambda p:(p[1],p[0]))
            got=min_touch_cover(L,F,T,cap)
            self.assertEqual(tuple(got["minimum_count_then_touch"]["cost"][:2]),want)
            self.assertEqual(tuple(got["minimum_touch_then_count"]["cost"][:2]),touch)
    def test_multiunit_deficit_refused(self):
        L=[(i,0,4,"HMR") for i in range(3)]
        with self.assertRaises(ValueError):min_touch_cover(L,[],[(1,1,0,0,0,0,0,33,80)]*3,1)
if __name__=="__main__":unittest.main()
