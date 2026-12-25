import copy,json,random,unittest
from axiom_gtc.omega_block_pivot import exchange,group_paths
from axiom_gtc.omega_chart_compiler import Chart,Unsupported
from axiom_gtc.omega_chart_packets import compile_packets
from apedp_dyn.omega_packet_certificate import verify_packets
from axiom_gtc.omega_pebble import plan,lower
from apedp_dyn.omega_pebble_certificate import verify,optimal_cost
from axiom_gtc.omega_tower_field import tensor,inverse_recipe,division_recipe,compact_classical
from apedp_dyn.omega_tower_certificate import verify_tensor,verify_inverse,inverse
from scientia_x.omega_nonlinear_discovery import shortest_path,distance_table
from apedp_dyn.omega_nonlinear_certificate import check_distances
from scientia_x.omega_shannon_xag import synthesize
from apedp_dyn.omega_xag_certificate import verify as xag_verify
from omega.omega_discrimination_panel import design
from apedp_dyn.omega_panel_certificate import verify_panel
from axiom_loop.research.omega_r5_portfolio import compare
def g(o,*q,b=None,h=None):return o,q,b,h
class OmegaR5(unittest.TestCase):
    def test_group_paths(self):
        self.assertEqual([len(group_paths(k)) for k in range(3)],[6,36,648])
        a=Chart.make([0,1,2],{3:frozenset((1,5,6)),4:frozenset((2,5,6))})
        b,ops=exchange(a,(3,4),(0,1),128,3,5)
        self.assertEqual(len(ops),1);self.assertEqual(ops[0][0],'CSWAP');self.assertEqual(b.slots,(3,4,2))
        bad=Chart.make([0,1,2],{3:frozenset((1,5,6)),4:frozenset((1,5,6))})
        with self.assertRaises(Unsupported):exchange(bad,(3,4),(0,1),128,3,5)
    def test_packets(self):
        entry={2:[1,2]};ops=[g('PUSH_CONDITION',h=7),g('X',2),g('Z',2),g('X',2),g('POP_CONDITION')]
        a=compile_packets(3,entry,ops,random_base=100)
        self.assertTrue(a['complete']);verify_packets(3,entry,ops,a)
        bad=copy.deepcopy(a);bad['operations'].pop(1)
        with self.assertRaises(ValueError):verify_packets(3,entry,ops,bad)
    def test_pebble(self):
        nodes=[('XOR',0,1),('XOR',0,2),('AND',3,4),('XOR',0,5)]
        for m in (False,True):
            p=plan(3,nodes,[6],3,measurement=m);a=lower(3,nodes,[6],3,p)
            self.assertEqual(a['costed'],1 if m else 2);verify(3,nodes,[6],3,a)
            self.assertEqual(optimal_cost(3,nodes,[6],3,m)[0],a['costed'])
            bad=copy.deepcopy(a);bad['operations']=[x for x in bad['operations'] if x[0]!='Z']
            with self.assertRaises(ValueError):verify(3,nodes,[6],3,bad)
    def test_tensor(self):
        for d,r in [(2,3),(3,6),(6,15),(12,42)]:self.assertEqual(verify_tensor(d,tensor(d))['rank_upper'],r)
        t=list(tensor(12));t[0]=(t[0][0],t[0][1],t[0][2]^1)
        with self.assertRaises(ValueError):verify_tensor(12,t)
    def test_inverse_division(self):
        path=shortest_path(tuple(inverse(x,3) for x in range(8)))
        for d in (3,6,12):
            for f in (inverse_recipe,division_recipe):
                for base in (None,path):
                    a=compact_classical(f(d,base));z=verify_inverse(a)
                    self.assertEqual(z['inputs'],1<<(d*(1 if f==inverse_recipe else 2)))
        a=compact_classical(inverse_recipe(3));a['uncompute']=a['uncompute'][:-1]
        with self.assertRaises(ValueError):verify_inverse(a)
    def test_base_optimum(self):
        p=tuple(inverse(x,3) for x in range(8));d,_,_=distance_table(3)
        self.assertEqual(d[p],(3,5));self.assertEqual(check_distances(3,d)['states'],40320)
    def test_xag(self):
        tables=[0b10000000,0b11101000,0b01101001]
        for order in [[0,1,2],[2,1,0]]:
            c=synthesize(tables,3,order);xag_verify(3,tables,c)
            bad=copy.deepcopy(c);bad['outputs'][0]=0
            with self.assertRaises(ValueError):xag_verify(3,tables,bad)
    def test_panel(self):
        h=['a','b','c'];p=[{'cost':2,'intervals':{'a':[0,0],'b':[1,1],'c':[0,0]}},{'cost':1,'intervals':{'a':[0,0],'b':[2,2],'c':[0,0]}}]
        r=design(h,p);self.assertEqual(r['selected'],[1]);verify_panel(h,p,r)
        r['cost']=0
        with self.assertRaises(ValueError):verify_panel(h,p,r)
    def test_portfolio(self):
        from pathlib import Path
        root=Path(__file__).resolve().parents[1]/'docs'/'evidence'
        a=json.loads((root/'omega-r5-dqi-standard.json').read_text());b=json.loads((root/'omega-r5-dqi-inplace.json').read_text())
        r=compare(a,b);self.assertTrue(r['admit_local_research']);self.assertFalse(r['competition_promotion'])
        b['paired'][0]['tower']['value_errors']=1
        with self.assertRaises(ValueError):compare(a,b)
if __name__=='__main__':unittest.main()
