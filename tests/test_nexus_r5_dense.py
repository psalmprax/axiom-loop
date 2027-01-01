"""Dense coordinate cache and exact original-path partial inference checks."""
from __future__ import annotations
from pathlib import Path
import hashlib,json,os,sys,unittest
import numpy as np
from axiom_loop.nexus import learning_r5 as r5
from axiom_loop.nexus import learning_r5_dense as dense
from axiom_loop.nexus import learning_r4 as r4
ROOT=Path(os.environ.get("NEXUS_R5_DENSE_OUTPUT","nonexistent")).resolve()
GTC=Path(os.environ.get("NEXUS_R5_LEARNING_GTC","nonexistent")).resolve()
class DenseMemoTests(unittest.TestCase):
    def setUp(self):
        k=np.zeros((6,8,8,8));k.setflags(write=False);self.by={"legacy":k}
    def test_namespace_eviction_quarantine(self):
        cache=dense.DenseMemo(self.by,cap=8);e=("v",0);key=("ref_root",(e,"-"),2,8);codes=np.array([1,3]);p=np.eye(8)[codes]
        cache.put(key,codes,p);np.testing.assert_array_equal(cache.get(key,codes[::-1])[0],p[::-1])
        self.assertIsNone(cache.get(("supp_graph",key[1],2,8),codes))
        cache.put(key,codes,np.eye(8)[[1,2]])
        self.assertEqual(cache.report()["blocked_tokens"],1);self.assertIsNone(cache.get(key,codes))
        for mode in ("supp_graph","ref_tree"):
            cache.put((mode,key[1],2,8),codes,p)
        self.assertLessEqual(cache.report()["peak_allocated_rows"],8);self.assertLessEqual(cache.report()["allocated_rows"],8)
    def test_duplicate_context_conflict(self):
        cache=dense.DenseMemo(self.by);key=("ref_root",(("v",0),"-"),2,8)
        cache.put(key,np.array([2,2]),np.eye(8)[[1,2]])
        self.assertEqual(cache.report()["blocked_tokens"],1)
    def test_kernel_identity(self):
        cache=dense.DenseMemo(self.by)
        with self.assertRaises(ValueError):cache.validate_owner(dict(self.by))
        k=self.by["legacy"];k.setflags(write=True);k[0,0,0,0]=1;k.setflags(write=False)
        with self.assertRaises(ValueError):cache.validate_owner(self.by)
    def test_fresh_identity(self):self.assertEqual(len(dense.FRESH_SHA),64)

@unittest.skipUnless((ROOT/"study.json").is_file()and GTC.is_dir(),"dense actual model evidence unavailable")
class DenseEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=ROOT.parent/(ROOT.name+"-restored-inputs")/"restored"
        sys.path[:0]=[str(base/x/"llm")for x in ("shtuka-r12","shtuka-r10","shtuka-r9","shtuka-r8")]+[str(GTC/"scripts"),str(GTC/"src")]
        cls.old,cls.new=dense.make_classes()
    def test_partial_original_path_and_wrong_copy(self):
        from latent_representation import explicit_enumeration
        rng=np.random.default_rng(952377);k=rng.random((6,8,8,8));k/=k.sum(-1,keepdims=True);k.setflags(write=False)
        by={"legacy":k};memo=dense.DenseMemo(by)
        # Repeated one-input subtree, and two compound operands.
        a=("p",("v",0),("c",1));b=("x",("v",1),("c",2));e=("p",a,b)
        x=np.array([[i%4,j%3]for i,j in zip(range(10),range(10))])
        x2=x.copy();x2[0]=[7,7];x2[1]=[6,5]
        for q in (x,x2,x[::-1].copy()):
            old=self.old[0](q,by,None);new=self.new[0](q,by,memo)
            np.testing.assert_array_equal(old.tree(e,"legacy"),new.tree(e,"legacy"))
            np.testing.assert_array_equal(old.tree(e,"legacy"),new.tree(e,"legacy"))
            self.assertEqual(old.key(e,"legacy"),new.key(e,"legacy"))
        self.assertGreater(memo.report().get("partial_tree_rows_saved",0),0)
        # Shared latent copies in exact graph mode must remain correlated.
        e2=("p",a,a)
        old=self.old[1](x,by,None);new=self.new[1](x,by,memo)
        q=explicit_enumeration(e2,x,k)
        self.assertLess(float(np.max(abs(old.run(e2,"legacy")[0]-q))),dense.EPS)
        self.assertLess(float(np.max(abs(new.run(e2,"legacy")[0]-q))),dense.EPS)
        p=new.run(a,"legacy")[0];wrong=np.einsum("bi,bj,ijk->bk",p,p,k[4]);self.assertGreater(float(np.max(abs(wrong-q))),1e-6)
    def test_actual_receipt(self):
        d=json.loads((ROOT/"study.json").read_text());self.assertEqual(d["exact_weight_records"],22);self.assertEqual(d["fresh_tasks"],24)
        self.assertTrue(d["passed"]);self.assertEqual(d["independent_r4_entrypoint_cases"],44)
        self.assertEqual(hashlib.sha256((ROOT/"fresh-panel.json").read_bytes()).hexdigest(),dense.FRESH_SHA)
        self.assertEqual(hashlib.sha256((ROOT/"records.json").read_bytes()).hexdigest(),d["records_sha256"])
        x=d["totals"];self.assertEqual(x["words"],22*24*10);self.assertEqual(x["argmax_mismatches"],0);self.assertEqual(x["route_mismatches"],0);self.assertEqual(x["gate_mismatches"],0)
        self.assertLess(float(x["max_probability_delta"]),dense.EPS);self.assertLess(x["candidate_tree_row_evals"],x["baseline_tree_row_evals"])
        self.assertLessEqual(d["peak_memo_allocated_rows"],dense.CAP)
if __name__=="__main__":unittest.main()
