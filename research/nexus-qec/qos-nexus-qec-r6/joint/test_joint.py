import unittest,random
from collections import defaultdict
import adapter as a
class Test(unittest.TestCase):
 def test_four_state_exact(self):
    rng=random.Random(31013)
    for N,M,D in [(4,2,14985),(7,2,2985),(70,2,14985),(124,2,2985),(5,1,14985)]:
        loc=[{rng.randrange(1<<(N+M)):rng.randrange(1,8) for _ in range(5)} for _ in range(6)]
        dp=[defaultdict(int) for _ in range(4)];dp[0][0]=1
        for f in loc:
            for j in range(3,0,-1):
                for x,v in list(dp[j-1].items()):
                    for y,w in f.items():dp[j][x^y]+=v*w
        q=list(range(1<<N)) if N<10 else sorted({k&((1<<N)-1) for k in dp[3]})
        rows,_=a.mass(N,M,D,loc,q)
        for k,r in zip(q,rows):
            self.assertEqual(list(r),[sum(dp[i][k|(l<<N)]*D**(o-i) for i in range(o+1)) for o in (2,3) for l in range(1<<M)])
 def test_joint_map_vs_marginal(self):
    # Joint maximum 00 whereas marginal winner 01 (logical lane order little endian).
    # All four states considered simultaneously; zero mass falls back.
    x=a.classify([(0,0,0,0,8,7,0,7),(0,0,0,0,0,0,0,0)],a.np.array([0,1]),a.np.array([3,3],dtype=a.np.uint8),2,3)
    self.assertEqual(x.tolist(),[0,3])
 def test_actual_geometry(self):
    for b in 'xz':
        g=a.Geometry(10,1,3);a.geom.schedule.P=.005
        c,_=a.geom.schedule.noisy(g.circuit(b,8));self.assertEqual((c.num_detectors,c.num_observables),(80,2))
        loc,D,info=a.catalogue(c,.005,202701031700)
        self.assertEqual(D,2985);self.assertGreater(info['injected'],63)
        ds,o=c.compile_detector_sampler(seed=202701031700).sample(50,separate_observables=True,bit_packed=True)
        q,idx=a.c5.rows(ds);rows,_=a.mass(c.num_detectors,c.num_observables,D,loc,q)
        self.assertEqual(len(rows),len(q));self.assertTrue(all(len(r)==8 for r in rows))
    with self.assertRaises(ValueError):
        c,_=a.geom.schedule.noisy(a.Geometry(26,1,5).circuit('z',8));a.catalogue(c,.005,707)
if __name__=='__main__':unittest.main()
