"""Pure structural key/path correctness and two-round actual model timing evidence."""
from __future__ import annotations
from pathlib import Path
import hashlib,json,os,sys,unittest
import numpy as np
from axiom_loop.nexus import learning_r6 as r6
from axiom_loop.nexus import learning_r4 as r4

ROOT=Path(os.environ.get("NEXUS_R6_LEARNING_OUTPUT","nonexistent")).resolve()
GTC=Path(os.environ.get("NEXUS_R6_LEARNING_GTC","nonexistent")).resolve()

class PureMetadataTests(unittest.TestCase):
    def test_exact_key_semantics(self):
        a=("p",("v",0),("c",1));b=("p",a,a);c=("p",b,("x",("v",1),("c",3)))
        self.assertEqual(r6.structural_key(b,"binary"),(b,"-"))
        self.assertEqual(r6.structural_key(b,"legacy"),r6.structural_key(b,"binary"))
        self.assertEqual(r6.structural_key(c,"binary"),(c,"binary"))
        self.assertNotEqual(r6.structural_key(c,"legacy"),r6.structural_key(c,"binary"))
        self.assertFalse(r6.contains_mul(("c",0)));self.assertFalse(r6.contains_mul(("v",0)))
    def test_path_exact_for_batch_sizes(self):
        rng=np.random.default_rng(2026123111)
        for n in range(1,17):
            a=rng.random((n,8));b=rng.random((n,8));k=rng.random((8,8,8))
            path=list(r6.original_path(n))
            self.assertEqual(path,np.einsum_path("bi,bj,ijk->bk",a,b,k,optimize=True)[0])
            np.testing.assert_array_equal(np.einsum("bi,bj,ijk->bk",a,b,k,optimize=True),np.einsum("bi,bj,ijk->bk",a,b,k,optimize=path))
        self.assertEqual(r6.original_path.cache_info().currsize,16)
    def test_metadata_bounded_and_clear(self):
        r6.clear_metadata()
        for i in range(80):r6.structural_key(("v",i),"legacy")
        self.assertLessEqual(r6.structural_key.cache_info().currsize,32768)
        r6.clear_metadata()
        self.assertEqual(r6.structural_key.cache_info().currsize,0)
        self.assertEqual(r6.original_path.cache_info().currsize,0)
    def test_fresh_identity(self):self.assertEqual(len(r6.FRESH_SHA),64)

@unittest.skipUnless((ROOT/"study.json").is_file()and GTC.is_dir(),"actual R6 model evidence unavailable")
class ActualR6Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=ROOT.parent/(ROOT.name+"-restored-inputs")/"restored"
        sys.path[:0]=[str(base/x/"llm")for x in ("shtuka-r12","shtuka-r10","shtuka-r9","shtuka-r8")]+[str(GTC/"scripts"),str(GTC/"src")]
        cls.old,cls.new=r6.evaluator_classes()
    def test_exact_tree_original_path_and_joint(self):
        from latent_representation import explicit_enumeration
        rng=np.random.default_rng(2026123112);k=rng.random((6,8,8,8));k/=k.sum(-1,keepdims=True)
        by={"legacy":k,"binary":k}
        a=("p",("v",0),("c",1));b=("x",("v",1),("c",2));ds=[("p",a,b),("p",a,a),("x",("p",a,("v",2)),("p",a,("v",3))),("p",a,("v",2))]
        for n in (1,6,9,10,16):
            x=rng.integers(0,8,(n,4))
            for e in ds:
                a0=self.old[0](x,by,None);a1=self.new[0](x,by,None)
                self.assertEqual(a0.key(e,"legacy"),a1.key(e,"legacy"))
                np.testing.assert_array_equal(a0.tree(e,"legacy"),a1.tree(e,"legacy"))
                self.assertEqual(a0.tree_ops,a1.tree_ops)
                q=explicit_enumeration(e,x,k);o=self.old[1](x,by,None);z=self.new[1](x,by,None)
                p=o.run(e,"legacy")[0];v=z.run(e,"legacy")[0]
                self.assertLess(float(np.max(abs(p-q))),r6.EPS);np.testing.assert_array_equal(p,v)
    def test_two_cold_round_receipts(self):
        d=json.loads((ROOT/"study.json").read_text())
        self.assertTrue(d["passed"]);self.assertEqual(d["exact_weight_records"],22);self.assertEqual(d["unique_weight_count"],20)
        self.assertEqual(d["fresh_tasks"],48);self.assertEqual(d["archived_numeric_replay_cases"],1056)
        self.assertEqual(d["unique_fresh_words"],22*48*10);self.assertEqual(d["total_repeated_words"],2*22*48*10)
        self.assertEqual(d["independent_r4_entrypoint_cases"],44)
        self.assertEqual(hashlib.sha256((ROOT/"fresh-panel.json").read_bytes()).hexdigest(),r6.FRESH_SHA)
        self.assertEqual(hashlib.sha256((ROOT/"records.json").read_bytes()).hexdigest(),d["records_sha256"])
        for rr in d["round_totals"]:
            for key in ("argmax_mismatches","route_mismatches","gate_mismatches","anchor_byte_mismatch_cases","final_byte_mismatch_cases","work_mismatch_cases"):
                self.assertEqual(rr[key],0)
            self.assertEqual(float(rr["max_probability_delta"]),0.)
            self.assertEqual(rr["baseline_hits"],rr["candidate_hits"])
        for a in d["all_actual_model_arms"]:
            self.assertNotEqual(a["rounds"][0]["execution_order"],a["rounds"][1]["execution_order"])
            self.assertEqual(a["rounds"][0]["baseline_posterior_digest"],a["rounds"][1]["baseline_posterior_digest"])
            self.assertEqual(a["rounds"][0]["candidate_posterior_digest"],a["rounds"][1]["candidate_posterior_digest"])
        gate=all(q["candidate_full_with_archive_setup_ns"]<=0.95*q["baseline_full_with_archive_setup_ns"]and q["faster_arms"]>=16 for q in d["round_totals"])
        self.assertEqual(gate,d["scoped_runtime_candidate"]);self.assertFalse(d["automatic_promotion"])
        self.assertIn("R40:classical",d["matched_arm_groups"]);self.assertIn("R46:product",d["matched_arm_groups"])

if __name__=="__main__":unittest.main()
