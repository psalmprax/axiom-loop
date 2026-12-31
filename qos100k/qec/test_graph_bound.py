import unittest,collections
from fractions import Fraction
from graph_bound import make_circuit,graph_from_dem,prove
from graph_tight import tighter
from graph_count_tight import count_bound

class GraphBoundOracle(unittest.TestCase):
    def test_exact_walk_enumeration(self):
        for basis in 'xz':
            c=make_circuit(basis,3);N=c.num_detectors
            _,edges,n=graph_from_dem(c);adj=[[] for _ in range(n)]
            lab={0:[],1:[]}
            for j,(u,v,l,p,m) in enumerate(edges):
                adj[u].append((v,j,p));adj[v].append((u,j,p))
                if v>=N:lab[l].append(v)
            t=32; K=5; plain=Fraction(0); counted=Fraction(0); paths=0
            def walk(v,last,ps):
                nonlocal plain,counted,paths
                l=len(ps)
                if v in lab[0]:
                    paths+=1
                    self.assertGreaterEqual(l,3)
                    w=Fraction(1); poly=[Fraction(1)]
                    for p in ps:
                        w*=((1-p)/t+t*p)
                        nex=[Fraction(0)]*(len(poly)+1)
                        for j,z in enumerate(poly):nex[j]+=z*(1-p);nex[j+1]+=z*p
                        poly=nex
                    plain+=w;counted+=sum(poly[(l+1)//2:])
                if l==K:return
                for u,j,p in adj[v]:
                    if j!=last:walk(u,j,ps+[p])
            for v in lab[1]:walk(v,-1,[])
            row,_=tighter(c,3,edges,t,K)
            row2,_=count_bound(c,3,edges,t,K)
            self.assertGreater(paths,0)
            self.assertGreaterEqual(Fraction(row['finite_upper']),plain)
            self.assertGreaterEqual(Fraction(row2['finite_upper']),counted)
            self.assertLess(Fraction(row2['finite_upper'])-counted,Fraction(1,100))
    def test_logical_path(self):
        for b in 'xz':
            row,_=prove(make_circuit(b,11))
            self.assertEqual(row['shortest_logical_path'],11)
            self.assertEqual(row['physical_data_and_measurement_qubits'],241)

if __name__=='__main__':unittest.main()
