import unittest,tempfile,random,itertools,json
from cache_study import *
class CacheTests(unittest.TestCase):
    def test_exact_toy(self):
        rng=random.Random(22299)
        for trial in range(10):
            N=6;loc=[{rng.randrange(1<<(N+1)):rng.randint(1,10) for _ in range(8)} for _ in range(8)]
            qs=list(range(1<<N))
            a,_=call(BASE/'order3',N,loc,qs);b,_=call(HERE/'fast_order3',N,loc,qs)
            self.assertEqual(a,b)
            # Independent distinct location polynomial, no power-sum identity.
            dp=[defaultdict(int) for _ in range(4)];dp[0][0]=1
            for f in loc:
                for i in range(3,0,-1):
                    for x,v in list(dp[i-1].items()):
                        for y,w in f.items():dp[i][x^y]+=v*w
            for q,row in zip(qs,b):
                vals=[]
                for order in (2,3):
                    for l in (0,1):vals.append(sum(dp[i][q|(l<<N)]*DEN**(order-i) for i in range(order+1)))
                self.assertEqual(list(row),vals)
    def test_actual_cache(self):
        c=circuit('x',3)[0];loc,_,_=catalogue(c,81712)
        qs=[0,1,7,17,95,421,123]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'cache.json';pin,_=build(p,c,loc,qs[:4]);cache=load(p,pin,c,loc)
            m,miss,_=fetch(cache,c,loc,qs);truth,_=call(BASE/'order3',c.num_detectors,loc,qs)
            self.assertEqual(m,truth);self.assertEqual(miss,3)
            z=json.loads(p.read_text());z['entries'][0][1]+=1;p.write_bytes(canonical(z)+b'\n')
            with self.assertRaises(ValueError):load(p,pin,c,loc)
            pin2,_=build(p,c,loc,qs[:4])
            with self.assertRaises(ValueError):load(p,pin2,circuit('z',3)[0],loc)
    def test_api_fast(self):
        from api_fast import decode_fast
        c=circuit('x',3)[0];ds,o=c.compile_detector_sampler(seed=81713).sample(128,separate_observables=True,bit_packed=True)
        a=decode_fast(c,ds)
        from api import decode_circuit
        b=decode_circuit(c,ds)
        self.assertTrue(all(np.array_equal(a[k],b[k]) for k in ('correlated','order2','order3')))
        with self.assertRaises(ValueError):decode_fast(c,ds,cache_path='untrusted.json')
    def test_exact_odd_partition(self):
        # Exhaustive small group-ring direct triple vs chosen-bit algebra.
        rng=random.Random(166);A={i:rng.randint(1,7) for i in range(16)}
        for q in range(1,16):
            bit=q&-q;A1={k:v for k,v in A.items() if k&bit}
            full=sum(a*b*c for x,a in A.items() for y,b in A.items() for z,c in A.items() if x^y^z==q)
            split=3*sum(a*b*c for x,a in A1.items() for y,b in A.items() for z,c in A.items() if x^y^z==q)-2*sum(a*b*c for x,a in A1.items() for y,b in A1.items() for z,c in A1.items() if x^y^z==q)
            self.assertEqual(full,split)
if __name__=='__main__':unittest.main()
