import unittest,random,tempfile
from pathlib import Path
from collections import defaultdict
import adapter as a
class Test(unittest.TestCase):
 def test_toy_independent(self):
    rng=random.Random(1113);op=a.exe({'variant':'r6_fused'})
    for N in (1,3,6,9,65,125):
        loc=[{rng.randrange(1<<(N+1)):rng.randint(1,10) for _ in range(7)} for _ in range(9)]
        dp=[defaultdict(int) for _ in range(4)];dp[0][0]=1
        for f in loc:
            for i in range(3,0,-1):
                for x,v in list(dp[i-1].items()):
                    for y,w in f.items():dp[i][x^y]+=v*w
        qs=list(range(1<<N)) if N<10 else sorted({k&((1<<N)-1) for k in dp[2]})
        out,_=a.c5.call(op,N,loc,qs);base,_=a.c5.call(a.exe(a.baseline_config()),N,loc,qs)
        self.assertEqual(out,base)
        for q,row in zip(qs,out):
            vals=[sum(dp[i][q|(l<<N)]*a.c5.DEN**(o-i) for i in range(o+1)) for o in (2,3) for l in (0,1)]
            self.assertEqual(vals,list(row))
 def test_actual_api(self):
    c=a.c5.circuit('z',3)[0];ds,o=c.compile_detector_sampler(seed=202701031001).sample(2000,separate_observables=True,bit_packed=True)
    loc,_,_=a.c5.catalogue(c,202701031001);q,inv=a.c5.rows(ds);row,_=a.c5.call(a.exe(a.baseline_config()),c.num_detectors,loc,q)
    p=a.decode_circuit(c,ds)
    p2,p3=a.c5.classify(row,inv,p['correlated'])
    self.assertTrue(a.np.array_equal(p2,p['order2']));self.assertTrue(a.np.array_equal(p3,p['order3']))
    with self.assertRaises(ValueError):a.decode_circuit(c,a.np.zeros((2,2),dtype=a.np.uint8))
 def test_digest_refusal(self):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'decoder.json';p.write_text('{}')
        self.assertFalse(a.verify(a.baseline_config(),1,dict(scope=a.SCOPE,artifacts={'decoder.json':'0'*64}),d))
if __name__=='__main__':unittest.main()
