import json,tempfile,unittest
from lane_bound import *
class LaneTests(unittest.TestCase):
    def test_receipt_reconstruction(self):
        self.assertTrue(verify_receipt(Path(__file__).parent/'receipt.json'))
    def test_tamper(self):
        p=Path(__file__).parent/'receipt.json';r=json.loads(p.read_text())
        r['joint_actual_selected_lane_bound']['numerator']+=1
        with tempfile.TemporaryDirectory() as d:
            q=Path(d)/'edited.json';q.write_text(json.dumps(r))
            with self.assertRaises(ValueError):verify_receipt(q)
    def test_correctable_controls(self):
        native=json.loads((Path(__file__).parent/'native-hist.json').read_text())
        native['rows'][2]['x'][0]=1
        with self.assertRaises(ValueError):certificate(native,json.loads((BASE/'output/rate-bound-receipt.json').read_text()))
    def test_tail_exact(self):
        for p in (1,10**70,10**78):
            q=Fraction(p,S)
            r=sum(math.comb(7,w)*q**w*(1-q)**(7-w) for w in range(3,8))
            self.assertEqual(tail(p,7,2),ceil(r))
if __name__=='__main__':unittest.main()
