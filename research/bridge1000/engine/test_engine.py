"""Fresh replay of serialized case inputs and exhaustive bounded scalar algebra laws."""
import unittest,json
from itertools import product
from pathlib import Path
from copy import deepcopy
from fractions import Fraction
from representation_bridge import *
R=Path(__file__).parent

class BridgeTests(unittest.TestCase):
    def test_serialized_cases(self):
        rows=json.loads((R/'cases.json').read_text());self.assertEqual([r['id']for r in rows],list(range(640,820)))
        for r in rows:
            with self.subTest(id=r['id']):
                s=r['input']['spec'];status=r['status']
                if status=='refused':
                    for fn in (evaluate,oracle,certify,optimize):
                        with self.assertRaises(Refused):fn(s)
                else:
                    c=r['certificate'];self.assertTrue(verify(s,c));self.assertEqual(c['output'],oracle(s))
                    t=deepcopy(c);t['trace'].append({'corruption':True});self.assertFalse(verify(s,t))
                    if status=='pass':
                        x=r['input'];chart=transport_certificate(s,x['rename'],x['state_permutations'],{int(i):a for i,a in x['factor_axis_orders'].items()})
                        self.assertEqual(chart['pullback_values'],r['pullback_values']);self.assertEqual(chart['target']['output'],r['transported_output'])
                        self.assertEqual(digest(chart['transported_spec']),r['transported_spec_sha256'])
                        opt=optimize(s);self.assertEqual(opt['saved_operations'],r['optimization']['saved_operations']);self.assertTrue(verify(s,opt['certificate']))
                    elif status=='counterexample':
                        self.assertNotEqual(r['actual_comparison'],r['input']['deliberately_wrong_result'])
                    else:self.fail('unexpected failed case')
    def test_scalar_laws(self):
        F=Fraction
        samples={'boolean':[True,False],'counting':[0,1,3,7],'probability':[F(0),F(1,2),F(2),F(5,3)],'rational':[F(-2),F(0),F(1,3),F(3)],'amplitude':[(F(-1),F(2)),(F(0),F(0)),(F(1),F(0)),(F(0),F(1))],'minplus':[None,F(-3),F(0),F(2,5)]}
        checks=0
        for k,vals in samples.items():
            r=Ring(k)
            for x in vals:
                self.assertEqual(r.add(x,r.zero),x);self.assertEqual(r.mul(x,r.one),x);self.assertEqual(r.mul(x,r.zero),r.zero);checks+=3
            for x,y,z in product(vals,repeat=3):
                self.assertEqual(r.add(x,y),r.add(y,x));self.assertEqual(r.mul(x,y),r.mul(y,x))
                self.assertEqual(r.add(r.add(x,y),z),r.add(x,r.add(y,z)))
                self.assertEqual(r.mul(r.mul(x,y),z),r.mul(x,r.mul(y,z)))
                self.assertEqual(r.mul(x,r.add(y,z)),r.add(r.mul(x,y),r.mul(x,z)))
                checks+=5
        print('bounded scalar law checks:',checks)
    def test_isolated_variables(self):
        expected={'boolean':True,'counting':6,'probability':'6','rational':'6','amplitude':['6','0'],'minplus':'0'}
        for k in DOMAINS:
            s={'semiring':k,'variables':{'x':2,'y':3},'factors':[],'keep':[]}
            self.assertEqual(certify(s)['output']['values'],[expected[k]])
    def test_resource_and_chart_validation(self):
        s={'semiring':'counting','variables':{'x':64,'y':64,'z':64},'factors':[],'keep':[]}
        with self.assertRaises(Refused):certify(s)
        s={'semiring':'counting','variables':{'x':2,'y':2},'factors':[],'keep':['x']}
        with self.assertRaises(Refused):transport(s,{'x':'y'})
        with self.assertRaises(Refused):transport(s,state_permutations={'x':[0,0]})
        with self.assertRaises(Refused):certify(s,order=['x'])
        c=certify({'semiring':'amplitude','variables':{'x':2},'factors':[{'scope':['x'],'values':[[1,0],[-1,0]]}],'keep':[]})
        with self.assertRaises(Refused):born_probability(c['output'])
if __name__=='__main__':unittest.main(verbosity=2)
