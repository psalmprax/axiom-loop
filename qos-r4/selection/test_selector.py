import json,tempfile,unittest
from pathlib import Path
from selector import Selector,features,MAX_SCAN,digest
from typed_selector import order_typed,train_typed
from benchmark_selection import ROOT,registry,make_seed,controller,make_case

class SelectionTests(unittest.TestCase):
    def model(self):return json.loads((Path(__file__).parent/"model.json").read_text())
    def test_all_eligible_preserved(self):
        r=registry();rows=[(p,p.manifest())for p in r];s=Selector(self.model())
        c=make_case("inverse",812)
        got=s(c,rows,[])
        self.assertEqual({id(x[0])for x in got},{id(x[0])for x in rows})
        self.assertEqual(len(got),len(rows))
        with self.assertRaises(ValueError):s(c,rows+rows[:1],[])
    def test_bounded_scan_and_restart(self):
        c={"version":"qos.circuit.v1","qubits":100000,"gates":[["X",i%100000]for i in range(100000)],"measure":[0]}
        f=features(c);self.assertLessEqual(f["sampled_rows"],MAX_SCAN)
        r=registry();p=[(x,x.manifest())for x in r];h=[{"pass":"disjoint_inverse","fingerprint":p[1][1]["fingerprint"],"decision":"rejected","output":digest(c),"output_metric":{"gates":100000,"toffoli_like":0},"input_metric":{"gates":100000,"toffoli_like":0}}]
        a=Selector(self.model());b=Selector(self.model())
        self.assertEqual([x[1]for x in a(c,p,h)],[x[1]for x in b(c,p,h)])
        a(c,p,h);self.assertEqual(a.work["feature_scans"],1)
    def test_model_frozen_and_holdout_disjoint(self):
        m=self.model();s=Selector(m);h=s.model_sha256;m["stats"].clear();self.assertEqual(digest(s.model),h)
        root=Path(__file__).parent/"results";a=json.loads((root/"development-panel.json").read_text());b=json.loads((root/"fresh-panel.json").read_text())
        self.assertFalse({digest(x["circuit"])for x in a}&{digest(x["circuit"])for x in b})
        self.assertEqual(s.model["fresh_fixture_sha256"],(root/"fresh-panel.sha256").read_text().strip())
    def test_actual_controller_restart_and_portfolio_extension(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d);case={"circuit":make_case("inverse",8721)}
            # Use two old pass identities and extend one; no changed
            # fingerprints are lost or silently marked tried.
            reg=registry();base=reg[:2]
            refs=[]
            for name in ("paused","whole"):
                root=p/name;root.mkdir();db,receipt,seed=make_seed(case,root)
                cp=root/"cp";a=controller.adopt_r3(cp,db,receipt,prior_registry=seed)
                if name=="paused":
                    first=controller.run(cp,base,selector=Selector(self.model()),max_passes=1,trusted_anchor=a["anchor"])
                    r=controller.run(cp,reg,selector=Selector(self.model()),trusted_anchor=first["anchor"])
                else:r=controller.run(cp,reg,selector=Selector(self.model()),trusted_anchor=a["anchor"])
                self.assertEqual(r["state"],"converged");refs.append(r)
            self.assertEqual(refs[0]["best_metric"],refs[1]["best_metric"])
            self.assertEqual(refs[0]["best_sha256"],refs[1]["best_sha256"])
    def test_typed_no_suppression(self):
        d={"family":"phase","variant":"chart","width":10000000}
        transitions={"a":("phase","sandwich","chart"),"b":("phase","chart","complement")}
        m=train_typed([])
        self.assertEqual(order_typed(d,["a","b"],m,"pareto",transitions),["b","a"])
        with self.assertRaises(ValueError):order_typed(d,["a","a"],m,"pareto",transitions)
if __name__=="__main__":unittest.main()
