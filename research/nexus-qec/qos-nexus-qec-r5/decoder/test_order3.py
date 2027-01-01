import unittest,itertools,json,random
from study import *
from api import decode_circuit
def brute(loc,N):
    out=[defaultdict(int) for _ in range(4)]
    out[0][0]=1
    # dynamic distinct-location expansion with fresh temporary levels, no Newton identity.
    for f in loc:
        for i in range(3,0,-1):
            for x,v in list(out[i-1].items()):
                for y,w in f.items():out[i][x^y]+=v*w
    return out
class Test(unittest.TestCase):
    def test_exact_toy(self):
        rng=random.Random(22241)
        for k in range(10):
            N=4;loc=[]
            for j in range(8):
                f=defaultdict(int)
                for i in range(4):f[rng.randrange(1<<(N+1))]+=rng.randint(1,9)
                loc.append(dict(f))
            states=list(range(1<<N));m,_=cpp_mass(N,loc,states);e=brute(loc,N)
            for s,row in zip(states,m):
                exact=[]
                for order in (2,3):
                    for l in (0,1):exact.append(sum(e[i][s|(l<<N)]*DEN**(order-i) for i in range(order+1)))
                self.assertEqual(list(row),exact)
    def test_frozen_real_order2(self):
        # Actual published R1 exact integer table and all its 13K syndromes.
        from order2_adapter import table
        for b in 'xz':
            cat=json.loads((OLD/f'census-{b}.json').read_text())
            ev=cat['event_catalogue'];loc=[defaultdict(int) for _ in range(cat['categorical_locations'])]
            for i,domain,s,l in ev:loc[i][s|(l<<24)]+=15//domain
            keys,mass,pred=table(ev);m,_=cpp_mass(24,loc,[int(k) for k in keys])
            self.assertTrue(all(tuple(map(int,v))==x[:2] for v,x in zip(mass,m)))
    def test_actual_distinct_physical_subset(self):
        c=stress_circuit('z',3);loc,_,_=catalogue(c,20261231899);loc=loc[:20]
        e=brute(loc,24)
        keys=sorted({x&((1<<24)-1) for i in e for x in i})
        m,_=cpp_mass(24,loc,keys)
        for s,row in zip(keys,m):
            exact=[]
            for order in (2,3):
                for l in (0,1):exact.append(sum(e[i][s|(l<<24)]*DEN**(order-i) for i in range(order+1)))
            self.assertEqual(list(row),exact)
    def test_api(self):
        c=circuit('x',3)[0];ds,o=c.compile_detector_sampler(seed=8).sample(128,separate_observables=True,bit_packed=True)
        r=decode_circuit(c,ds);self.assertEqual(len(r['order3']),128)
        with self.assertRaises(ValueError):decode_circuit(c,ds[:,:2])
        bad=c.copy();bad.append('E',[stim.target_x(0)],.1)
        with self.assertRaises(ValueError):decode_circuit(bad,ds)
if __name__=='__main__':unittest.main()
