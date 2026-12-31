import json,tempfile,unittest
from pathlib import Path
from discover_decoder import *
from verify_decoder import validate
from admission import AdmittedDecoder
class Tests(unittest.TestCase):
    def test_exact_admission_simple(self):
        D,tail=100,10
        prop={0:{0},1:{1},2:{0}}
        obs={0:[20,1],1:[9,10],2:[1,20]}
        out=admitted_table(prop,obs,tail)
        self.assertEqual(out,{0:0})
        exact_check(out,obs,tail)
        with self.assertRaises(ValueError):exact_check({0:1},obs,tail)
    def test_frozen_independent(self):
        result=validate(Path(__file__).parent/'receipt.json')
        self.assertTrue(result['passed']);self.assertEqual(sum(r['independent_checked'] for r in result['rows']),1730)
    def test_tamper(self):
        r=json.loads((Path(__file__).parent/'receipt.json').read_text())
        r['rows'][0]['certificates'][0]['logical']^=1
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'tamper.json';p.write_text(json.dumps(r))
            with self.assertRaises(ValueError):validate(p)
            with self.assertRaises(ValueError):AdmittedDecoder(p,'x',17)
    def test_dispatch(self):
        a=AdmittedDecoder(Path(__file__).parent/'receipt.json','x',17)
        ds,obs=a.circuit.compile_detector_sampler(seed=917).sample(1024,separate_observables=True)
        pred=a.decode(ds);self.assertEqual(pred.shape,obs.shape)
        with self.assertRaises(ValueError):a.decode(ds[:,:23])
        with self.assertRaises(ValueError):a.decode(ds.astype(float))
if __name__=='__main__':unittest.main()
