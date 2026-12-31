"""Actual-model exact structural evaluator regression tests."""
from __future__ import annotations
from pathlib import Path
import hashlib,json,os,sys,unittest
import numpy as np
from axiom_loop.nexus import learning_r4 as r4

ROOT=Path(os.environ.get("NEXUS_R4_LEARNING_OUTPUT","nonexistent")).resolve()
GTC=Path(os.environ.get("NEXUS_R4_LEARNING_GTC","nonexistent")).resolve()

class ManifestTests(unittest.TestCase):
    def test_locked_archive_and_panel_identities(self):
        self.assertEqual(len(r4.ARCHIVES),7)
        self.assertTrue(all(len(h)==64 for _,h in r4.ARCHIVES.values()))
        self.assertEqual(len(r4.FRESH_SHA),64)

@unittest.skipUnless((ROOT/"study.json").is_file()and GTC.is_dir(),"actual R4 model study not present")
class ExactModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=ROOT/"restored"
        sys.path[:0]=[str(base/x/"llm")for x in ("shtuka-r12","shtuka-r10","shtuka-r9","shtuka-r8")]+[str(GTC/"scripts"),str(GTC/"src")]
        cls.Old,cls.New=r4.evaluator_classes()
    def test_independent_explicit_joint_and_copy_counterexample(self):
        from latent_representation import explicit_enumeration
        rng=np.random.default_rng(20261231)
        k=rng.random((6,8,8,8));k/=k.sum(-1,keepdims=True)
        xx=rng.integers(0,8,(12,4));a=("p",("v",0),("v",1));b=("x",("v",2),("v",3))
        ds=[("p",a,b),("p",a,a),("x",("p",a,("v",2)),("p",a,("v",3))),("p",a,("v",2))]
        wrong=0
        for e in ds:
            oracle=explicit_enumeration(e,xx,k)
            old=self.Old(xx,{"legacy":k});new=self.New(xx,{"legacy":k})
            q,fo,_=old.run(e,"legacy");z,fn,_=new.run(e,"legacy")
            self.assertEqual(fo,fn);self.assertLess(float(np.max(abs(q-oracle))),r4.EPS);self.assertLess(float(np.max(abs(z-oracle))),r4.EPS)
            if e==("p",a,a):
                p=new.run(a,"legacy")[0];invalid=np.einsum("bi,bj,ijk->bk",p,p,k[4]);wrong=int(np.max(abs(invalid-oracle))>1e-6)
        self.assertEqual(wrong,1)
    def test_frozen_r12b_baseline_stress(self):
        old=json.loads((ROOT/"restored/shtuka-r12b/llm/early-exit/receipt.json").read_text())
        d=json.loads((ROOT/"study.json").read_text())
        records=json.loads((ROOT/"records.json").read_text())
        count=0
        for r in records:
            if r["panel"]!="archived-stress":continue
            item=next(p for p in old["arms"][r["arm"]]["panels"]if p["panel"]=="stress")["rows"][r["case"]]
            self.assertEqual(r["baseline_words"],item["prediction"])
            self.assertEqual(r["gate"],item["geometry"])
            count+=1
        self.assertEqual(count,22*16)
        p=d["totals"]["archived-stress"];q=old["panels"]["stress"]
        self.assertEqual(p["baseline_hits"],q["early_hits"])
        self.assertEqual(p["baseline_calls"],q["calls_early"])
        self.assertLess(abs(float(p["baseline_nll"])-q["early_nll"]),1e-8)
    def test_actual_weight_and_route_replays(self):
        d=json.loads((ROOT/"study.json").read_text())
        self.assertTrue(d["passed"]);self.assertEqual(d["exact_weight_count"],22)
        self.assertEqual(d["unique_weight_count"],20)
        self.assertEqual(d["archived_numeric_replay_cases"],22*48)
        self.assertEqual(hashlib.sha256((ROOT/"fresh-panel.json").read_bytes()).hexdigest(),r4.FRESH_SHA)
        self.assertEqual(hashlib.sha256((ROOT/"records.json").read_bytes()).hexdigest(),d["records_sha256"])
        for p in d["totals"].values():
            self.assertEqual(p["argmax_mismatches"],0);self.assertEqual(p["route_mismatches"],0);self.assertEqual(p["gate_mismatches"],0)
            self.assertLess(float(p["max_probability_delta"]),r4.EPS)
            self.assertEqual(p["baseline_hits"],p["candidate_hits"])

if __name__=="__main__":unittest.main()
