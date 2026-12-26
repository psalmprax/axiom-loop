import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import cross_verified_study as s
from axiom_loop.core import IntegrityError
class AdapterGateTests(unittest.TestCase):
    def test_math_forgetting_vetoes_speed(self):
        base={"proved":1,"nodes":4,"median_seconds":2.,"rows":[{"key":"a","proved":True}]}
        cand={"proved":0,"nodes":1,"median_seconds":.01,"rows":[{"key":"a","proved":False}]}
        self.assertFalse(s.recipe_compare(base,cand)["eligible"])
    def test_quantum_regression_not_hidden_by_aggregate(self):
        def row(k,ops):return {"key":k,"cost":{"operations":ops,"toffoli_like":0,"local_width":2}}
        base={"operations":10,"toffoli_like":0,"local_width":4,"seconds":1.,"rows":[row("a",5),row("b",5)]}
        cand={"operations":8,"toffoli_like":0,"local_width":4,"seconds":1.,"rows":[row("a",6),row("b",2)]}
        self.assertFalse(s.circuit_compare(base,cand)["eligible"])
    def test_pin_manifest_detects_edit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);f=root/"judge.py";f.write_text("pass\n")
            manifest=root/"pin.json";manifest.write_text(json.dumps({"gtc":{"files":{"judge.py":hashlib.sha256(f.read_bytes()).hexdigest()}}}))
            with patch.object(s,"PIN_FILE",manifest):
                s.check_manifest({"gtc":root});f.write_text("different\n")
                with self.assertRaises(IntegrityError):s.check_manifest({"gtc":root})
if __name__=="__main__":unittest.main()
