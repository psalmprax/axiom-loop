"""R5 memo correctness, namespace isolation and actual frozen-model evidence."""
from __future__ import annotations
from pathlib import Path
import hashlib,json,os,sys,unittest
import numpy as np
from axiom_loop.nexus import learning_r5 as r5
from axiom_loop.nexus import learning_r4 as r4

ROOT=Path(os.environ.get("NEXUS_R5_LEARNING_OUTPUT","nonexistent")).resolve()
GTC=Path(os.environ.get("NEXUS_R5_LEARNING_GTC","nonexistent")).resolve()
class MemoTests(unittest.TestCase):
    def setUp(self):
        k=np.zeros((6,8,8,8));k.setflags(write=False);self.by={"legacy":k}
    def test_dependency_projection_and_shape(self):
        memo=r5.SessionMemo(self.by,cap=8);e=("p",("v",0),("c",1));key=(e,"-")
        x=np.array([[1,2],[3,4]]);p=np.eye(8)[[2,4]]
        self.assertEqual(r5.dependencies(e),(0,));memo.put("ref_root",e,key,x,p)
        # Second input does not affect an expression referencing only first coordinate.
        x2=np.array([[3,7],[1,6]]);z=memo.get("ref_root",e,key,x2)
        np.testing.assert_array_equal(z[0],p[::-1])
        self.assertIsNone(memo.get("supp_graph",e,key,x2))
        self.assertIsNone(memo.get("ref_root",e,key,x2[:1]))
    def test_conflict_quarantine_and_lru_bound(self):
        memo=r5.SessionMemo(self.by,cap=2);e=("v",0);key=(e,"-");x=np.array([[1,2],[3,4]])
        p=np.eye(8)[[1,3]];memo.put("ref_root",e,key,x,p)
        memo.put("ref_root",e,key,x,np.eye(8)[[1,4]])
        self.assertEqual(memo.report()["blocked_tokens"],1);self.assertIsNone(memo.get("ref_root",e,key,x))
        memo.put("supp_graph",e,key,x,p)
        memo.put("supp_graph",e,key,np.array([[5,0],[6,0]]),np.eye(8)[[5,6]])
        self.assertLessEqual(memo.report()["retained_entries"],2)
        self.assertLessEqual(memo.report()["peak_entries"],2)
    def test_kernel_identity_and_shape(self):
        m=r5.SessionMemo(self.by)
        with self.assertRaises(ValueError):m.validate_owner(dict(self.by))
        with self.assertRaises(ValueError):r5.SessionMemo({"legacy":np.zeros(1)})
        with self.assertRaises(ValueError):r5.SessionMemo(self.by,cap=r5.MAX_ENTRIES+1)
        k=self.by["legacy"];k.setflags(write=True);k[0,0,0,0]=1;k.setflags(write=False)
        with self.assertRaises(ValueError):m.validate_owner(self.by)
    def test_duplicate_context_conflict(self):
        memo=r5.SessionMemo(self.by);e=("v",0);key=(e,"-");x=np.array([[1,2],[1,4]])
        memo.put("ref_root",e,key,x,np.eye(8)[[1,2]])
        self.assertEqual(memo.report()["blocked_tokens"],1);self.assertIsNone(memo.get("ref_root",e,key,x))
    def test_locked_panel(self):
        self.assertEqual(len(r5.FRESH_SHA),64)
        self.assertEqual(len(r5.SEEDS),2)

@unittest.skipUnless((ROOT/"study.json").is_file()and GTC.is_dir(),"actual R5 study not present")
class ActualEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=ROOT.parent/(ROOT.name+"-restored-inputs")/"restored"
        sys.path[:0]=[str(base/x/"llm")for x in ("shtuka-r12","shtuka-r10","shtuka-r9","shtuka-r8")]+[str(GTC/"scripts"),str(GTC/"src")]
        cls.classes=r5.make_memo_classes()
        cls.r4classes=r4.evaluator_classes()
    def test_exact_joint_and_repeat_cache(self):
        from latent_representation import explicit_enumeration
        rng=np.random.default_rng(952312)
        k=rng.random((6,8,8,8));k/=k.sum(-1,keepdims=True);k.setflags(write=False)
        by={"legacy":k};memo=r5.SessionMemo(by)
        # Shared ancestor: independent-tree approximation would be wrong; R5 must
        # preserve the original joint variable elimination and R4 copy behavior.
        a=("p",("v",0),("v",1));b=("x",("v",2),("v",3))
        ds=[("p",a,b),("p",a,a),("x",("p",a,("v",2)),("p",a,("v",3))),("p",a,("v",2))]
        x=rng.integers(0,8,(12,4));xr=x[::-1].copy()
        for e in ds:
            for t in (x,xr):
                old=self.r4classes[1](t,by);new=self.classes[1](t,by,memo)
                a0=old.run(e,"legacy");a1=new.run(e,"legacy");truth=explicit_enumeration(e,t,k)
                self.assertEqual(a0[1:],a1[1:]);self.assertLess(float(np.max(abs(a0[0]-truth))),r5.EPS)
                self.assertLess(float(np.max(abs(a1[0]-truth))),r5.EPS)
        self.assertGreater(memo.report().get("supp_graph_hits",0),0)
    def test_actual_fresh_weight_replay(self):
        d=json.loads((ROOT/"study.json").read_text())
        self.assertTrue(d["passed"]);self.assertEqual(d["exact_weight_records"],22);self.assertEqual(d["unique_weight_count"],20)
        self.assertEqual(d["fresh_tasks"],48);self.assertEqual(d["archived_numeric_replay_cases"],1056)
        self.assertEqual(hashlib.sha256((ROOT/"fresh-panel.json").read_bytes()).hexdigest(),r5.FRESH_SHA)
        self.assertEqual(hashlib.sha256((ROOT/"records.json").read_bytes()).hexdigest(),d["records_sha256"])
        x=d["totals"]
        self.assertEqual(x["words"],22*48*10);self.assertEqual(x["argmax_mismatches"],0);self.assertEqual(x["route_mismatches"],0);self.assertEqual(x["gate_mismatches"],0)
        self.assertLess(float(x["max_probability_delta"]),r5.EPS);self.assertEqual(x["baseline_hits"],x["candidate_hits"])
        self.assertLessEqual(d["peak_memo_rows"],r5.MAX_ENTRIES)
        self.assertLess(x["candidate_fallback_tree_ops"],x["baseline_fallback_tree_ops"])
        group=d["matched_arm_groups"]
        self.assertIn("R40:coherent",group);self.assertIn("R40:classical",group);self.assertIn("R46:coherent",group);self.assertIn("R46:classical",group)

if __name__=="__main__":unittest.main()
