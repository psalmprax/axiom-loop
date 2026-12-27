import json,unittest
from pathlib import Path
from axiom_hybrid import batch
class PortfolioTest(unittest.TestCase):
    def test_six_actual_entrypoints(self):
        x=json.loads(Path(__file__).with_name('examples.json').read_text());q=batch(x)
        self.assertEqual(len(q),6);self.assertEqual(q[0]['result']['status'],'admitted');self.assertIn('certificate',q[1]['result']);self.assertIn(q[2]['result']['status'],('IMPROVED','RETAINED'));self.assertEqual(len(q[3]['result']['coefficients']),3);self.assertTrue(all(q[4]['result']['certificate'].values()));self.assertEqual(len(q[5]['result']['argmax'][0]),8)
    def test_refusal_does_not_break_other_work(self):
        q=batch([{'kind':'bad','input':{}},{'kind':'hamiltonian','input':{'qubits':2,'terms':[[1,1,0]],'indices':[0,1],'powers':[2]}}]);self.assertEqual(q[0]['result']['status'],'refused');self.assertEqual(q[1]['result']['status'],'admitted')
