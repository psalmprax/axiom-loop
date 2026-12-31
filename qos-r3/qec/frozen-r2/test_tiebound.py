import unittest,itertools,json,collections
from pathlib import Path
from fractions import Fraction
import numpy as np
from graph_bound import make_circuit,graph_from_dem
from tiebound import count_bound,M
from tie_replay import weighted_decoder,independent_cost

class TieBoundOracle(unittest.TestCase):
    def test_tie_upper(self):
        # Exhaustive independent 4-way secondary perturbations, equal-size groups
        # of two and three edges, confirms exchange symmetry and the 1/M bound.
        for m,k in [(4,2),(4,3),(8,2)]:
            eq=gt=0
            for es in itertools.product(range(m),repeat=2*k):
                a=sum(es[:k]);b=sum(es[k:])
                eq+=a==b;gt+=a>b
            n=m**(2*k)
            self.assertLessEqual(Fraction(eq,n),Fraction(1,m))
            self.assertEqual(2*gt+eq,n)
            self.assertLessEqual(Fraction(gt+eq,n),Fraction(m+1,2*m))
    def test_exact_walk_enumeration(self):
        for basis in 'xz':
            c=make_circuit(basis,3);N=c.num_detectors
            _,edges,n=graph_from_dem(c);adj=[[] for _ in range(n)]
            lab={0:[],1:[]}
            for j,(u,v,l,p,m) in enumerate(edges):
                adj[u].append((v,j,p));adj[v].append((u,j,p))
                if v>=N:lab[l].append(v)
            K=5;exact=Fraction(0)
            def walk(v,last,ps):
                nonlocal exact
                l=len(ps)
                if v in lab[0]:
                    self.assertGreaterEqual(l,3)
                    a=[Fraction(1)]
                    for p in ps:
                        nex=[Fraction(0)]*(len(a)+1)
                        for j,z in enumerate(a):nex[j]+=z*(1-p);nex[j+1]+=z*p
                        a=nex
                    exact+=sum(Fraction(M+1,2*M)*a[k] if 2*k==l else a[k] for k in range((l+1)//2,l+1))
                if l==K:return
                for u,j,p in adj[v]:
                    if j!=last:walk(u,j,ps+[p])
            for v in lab[1]:walk(v,-1,[])
            row,_=count_bound(c,3,edges,32,K)
            upper=Fraction(row['finite_upper'])
            self.assertGreaterEqual(upper,exact)
            self.assertLess(upper-exact,Fraction(1,100))
    def test_large_graph_matching(self):
        rng=np.random.default_rng(864)
        for basis in 'xz':
            c=make_circuit(basis,13);_,es,n=graph_from_dem(c);N=c.num_detectors
            m,w,_=weighted_decoder(c,es,13)
            adj=[[] for _ in range(n)]
            for (u,v,*_),z in zip(es,w):adj[u].append((v,int(z)));adj[v].append((u,int(z)))
            for trial in range(10):
                syn=np.zeros(N,np.uint8)
                for i in rng.choice(len(es),3,replace=False):
                    u,v,*_=es[i];syn[u]^=1
                    if v<N:syn[v]^=1
                _,cost=m.decode(syn,return_weight=True)
                opt=independent_cost(adj,range(N,n),np.flatnonzero(syn))
                self.assertAlmostEqual(cost,opt,places=2)
    def test_admissions(self):
        r=json.loads(Path(__file__).with_name('tiebound_receipt.json').read_text())
        rows={x['distance']:x for x in r['rows'] if x['basis']=='z'}
        self.assertFalse(rows[9]['joint_both_100000_admitted'])
        self.assertTrue(rows[11]['joint_both_100000_admitted'])
        self.assertTrue(rows[13]['joint_both_10000000_admitted'])

if __name__=='__main__':unittest.main()
