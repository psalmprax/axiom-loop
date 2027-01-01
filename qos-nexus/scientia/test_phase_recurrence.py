import json,unittest
from phase_recurrence import *

class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records=discover(); cls.table=validate_table(cls.records)
    def test_exact_matrix_all_masks(self):
        for r in self.records:
            A,e,l=verify_one(r)
            z=A
            for n in range(1,13):
                if n>1:z=mul(z,A)
                self.assertEqual(z,tuple(l**(n-1)*x for x in A))
    def test_dense_full_state(self):
        for n in (4,7,10):
            for k in range(1,(n-1)//3+1):
                req={'version':'qos.stream.phasechain.v1','qubits':n,'cubic_tiles':k}
                out=execute(req,self.table)['observables']
                def f(v):
                    b=[(v>>i)&1 for i in range(n)]
                    return (sum(b[i]*b[i+1] for i in range(n-1))+
                       sum(b[3*i]*b[3*i+1]*(b[3*i+2]+b[3*i+3]) for i in range(k)))%2
                for q,r in enumerate(out):
                    x=sum(masks(q,i,n,k)[0]<<i for i in range(n))
                    z=sum(masks(q,i,n,k)[1]<<i for i in range(n))
                    total=sum((-1)**(f(v)+f(v^x)+(v&z).bit_count()) for v in range(1<<n))
                    overlap=(x&z).bit_count()
                    if overlap%2:self.assertEqual(total,0)
                    elif overlap%4==2:total=-total
                    self.assertEqual(total*(1<<r['denominator_exponent']),r['numerator']*(1<<n))
    def test_partition(self):
        for m in range(1,26):
            for k in range(1,m+1):
                n=3*m+1
                cuts=sorted({0,min(1,m),k,min(k+1,m),max(0,m-1),m})
                for a,b in zip(cuts,cuts[1:]):
                    for q in range(9):self.assertTrue(all(pattern(q,a,n,k)==pattern(q,i,n,k) for i in range(a,b)))
    def test_lazy_certification(self):
        req={'version':'qos.stream.phasechain.v1','qubits':10000000,'cubic_tiles':50000}
        lazy=CheckedOnUse(self.records)
        self.assertEqual(execute(req,lazy),execute(req,self.table))
        self.assertEqual(len(lazy.checked),15)
        key=next(iter(lazy.checked))
        recs=[dict(r) for r in self.records]
        target=next(r for r in recs if (r['cubic'],r['x'],r['z'])==key)
        target['lambda']+=1
        with self.assertRaises(ValueError):execute(req,CheckedOnUse(recs))
    def test_refusals(self):
        with self.assertRaises(ValueError):validate_table(self.records[:-1])
        with self.assertRaises(ValueError):validate_table(self.records[:-1]+[self.records[0]])
        with self.assertRaises(TypeError):self.table[(0,0,0)]=((1,2,3,4),0,1)
        for req in ({'version':'qos.stream.phasechain.v1','qubits':10000000,'cubic_tiles':50000,'noise':0},
                    {'version':'qos.stream.phasechain.v1','qubits':True,'cubic_tiles':1}):
            with self.assertRaises(ValueError):execute(req,self.table)
if __name__=='__main__':unittest.main()
