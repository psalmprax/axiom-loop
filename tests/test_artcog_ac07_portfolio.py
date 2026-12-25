import unittest
from axiom_loop.quantum.resource_portfolio import evaluate_local_portfolio
G=('X',(0,),None,None)
def compiler(n,rows,source):
    return {'width':1,'encode':[],'operations':[G],'decode':[]}
def verify(*_):return {'verified':True}
class ResourcePortfolioTest(unittest.TestCase):
    def test_local_only(self):
        r=evaluate_local_portfolio(2,[],[G,G],{'a':(compiler,verify)})
        self.assertEqual(r['selected'],'a')
        self.assertEqual(r['interface_width'],2)
        self.assertFalse(r['full_circuit_verified'])
        self.assertFalse(r['competition_promotion'])
    def test_adapter_cost_not_ignored(self):
        def expensive(*args):
            c=compiler(*args);c['encode']=[G,G];c['decode']=[G];return c
        r=evaluate_local_portfolio(2,[],[G,G],{'a':(expensive,verify)})
        self.assertEqual(r['selected'],'source')
        self.assertEqual(r['candidates'][0]['total']['operations'],4)
    def test_failed_proof(self):
        r=evaluate_local_portfolio(2,[],[G],{'a':(compiler,lambda *_:{'verified':False})})
        self.assertEqual(r['selected'],'source')
        self.assertEqual(len(r['rejected']),1)
    def test_malformed_gate(self):
        def bad(*args):
            c=compiler(*args);c['operations']=[('CX',(0,0),None,None)];return c
        r=evaluate_local_portfolio(2,[],[G],{'a':(bad,verify)})
        self.assertEqual(r['selected'],'source')
        self.assertEqual(len(r['rejected']),1)
    def test_toffoli_cost(self):
        def costly(*args):
            return {'width':3,'encode':[],'operations':[('CCX',(0,1,2),None,None)],'decode':[]}
        r=evaluate_local_portfolio(4,[],[G,G],{'a':(costly,verify)})
        self.assertEqual(r['selected'],'source')
    def test_ties_deterministic(self):
        r=evaluate_local_portfolio(2,[],[G,G],{'z':(compiler,verify),'a':(compiler,verify)})
        self.assertEqual(r['selected'],'a')
if __name__=='__main__':unittest.main()
