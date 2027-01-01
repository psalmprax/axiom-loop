import unittest,random
from fractions import Fraction as F
import numpy as np
from graph_bound import make_circuit,graph_from_dem
from graph_tight import ceilfrac
from precision_walk import B,L,SCALE,D,M,bound,div_round,normalize,sum_exact

class HighPrecisionOracle(unittest.TestCase):
    def test_long_division_scalar(self):
        rng=random.Random(631)
        z=[]
        for _ in range(1000):
            v=rng.randrange(0,SCALE*D)
            z.append(tuple((v//B**i)%B for i in range(L-1))+(v//B**(L-1),))
        z=np.array(z,np.int64);out=div_round(z.copy())
        for inp,result in zip(z,out):
            expect=(sum(int(z)*B**i for i,z in enumerate(inp))+D-1)//D
            self.assertEqual(sum(int(z)*B**i for i,z in enumerate(result)),expect)
    def test_exact_scalar_graph_walk(self):
        # Independent pure Python integer recurrence, no numpy limb routines.
        for basis in "xz":
            for d,K in [(3,5),(5,7)]:
                c=make_circuit(basis,d);_,edges,_=graph_from_dem(c);N=c.num_detectors;t=30
                oriented=[];outgoing={};start=[];end=[]
                for u,v,l,p,m in edges:
                    for a,b in [(u,v),(v,u)]:
                        j=len(oriented);w0=ceilfrac((1-p)/t,D);w1=ceilfrac(p*t,D)
                        oriented.append((a,b,w0,w1));outgoing.setdefault(a,[]).append(j)
                        if a>=N and l:start.append(j)
                        if b>=N and not l:end.append(j)
                ag={j:SCALE*(oriented[j][2]+oriented[j][3])//D for j in start}
                r=F(max(sum(oriented[h][2]+oriented[h][3] for h in outgoing[v] if h!=(j^1)) for j,(u,v,*_) in enumerate(oriented)),D)
                finite=F(0)
                for l in range(1,K+1):
                    finite+=F(sum(ag.get(j,0) for j in end),SCALE)
                    if l==K:break
                    destag={}
                    for j,v in ag.items():
                        _,u,*_=oriented[j]
                        for h in outgoing[u]:
                            if h==j^1:continue
                            destag[h]=destag.get(h,0)+v*(oriented[h][2]+oriented[h][3])
                    ag={k:(v+D-1)//D for k,v in destag.items()}
                tail=F(sum(ag.values()),SCALE)*r/(1-r)
                row,total=bound(c,d,edges,t,K)
                self.assertEqual(F(row["finite_upper"]),finite)
                self.assertEqual(F(row["tail_upper"]),tail)
                self.assertEqual(total,finite+tail)
if __name__=="__main__":unittest.main()
