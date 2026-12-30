"""Synthetic unit fixtures only: exercise gate branches, never benchmark evidence."""
import copy, hashlib, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from release_gate import SCHEMA,Gate,evaluate,EvidenceError,sha_file

class GateTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.m={"schema":SCHEMA,"release":"unit-fixture","tracks":[self.track("complete_decoder"),self.track("hybrid_quantum_llm")],"claims":{"promote_scopes":[],"promote_release":False}}
        self.pin()
    def tearDown(self): self.temp.cleanup()
    def save(self,name,body):
        path=self.root/name
        if isinstance(body,bytes):path.write_bytes(body)
        else:path.write_text(json.dumps(body,sort_keys=True),encoding="utf-8")
        return {"path":name,"sha256":sha_file(path)}
    def load(self,ref):return json.loads((self.root/ref["path"]).read_text())
    def change(self,ref,changes):
        old=self.load(ref);old.update(changes)
        ref.update(self.save(ref["path"],old))
    def track(self,s,evidence_kind="actual"):
        tag=s
        bl=self.save(tag+"-baseline.bin",b"fixture baseline "+tag.encode())
        ca=self.save(tag+"-candidate.bin",b"fixture candidate "+tag.encode())
        data=self.save(tag+"-test.dat",b"heldout synthetic fixture")
        config=self.save(tag+"-conditions.json",{"seed":1,"settings":"matched"})
        objective="q2_mean_tlike" if s=="complete_decoder" else "error_rate"
        limits={"failed":0 if s=="complete_decoder" else 10}
        if s=="complete_decoder":limits.update({k:0 for k in ("value_errors","restoration_errors","phase_errors","other_errors")})
        p=self.save(tag+"-panel.json",{"schema":SCHEMA,"scope":s,"panel_id":tag+"-heldout-v1","heldout":True,
                    "dataset":data,"conditions":config,"samples":100,"objective":objective,"limits":limits})
        def run(role,art,better):
            log=self.save(tag+"-"+role+".log",b"synthetic test-fixture execution log")
            r={"schema":SCHEMA,"scope":s,"artifact_sha256":art["sha256"],"panel_sha256":p["sha256"],
               "dataset_sha256":data["sha256"],"conditions_sha256":config["sha256"],"samples":100,
               "correct":100,"failed":0,"execution_evidence":[log]}
            if s=="complete_decoder":
                r.update(raw={"qubits":900 if not better else 889,"static_tlike":317207,"sampled_tlike_total":31500000,
                              "instructions":163000000},errors={k:0 for k in limits if k!="failed"})
            elif s=="hybrid_quantum_llm":
                r.update(correct=92 if better else 90,failed=8 if better else 10,model_kind="hybrid_quantum",
                         raw={"quantum_qubits":12,"quantum_calls":100,"nll_nano_sum":52000000000})
            else:r.update(correct=100 if better else 99,failed=0 if better else 1,raw={})
            return self.save(tag+"-"+role+".json",r)
        return {"scope":s,"status":"tested","evidence_kind":evidence_kind,"baseline_artifact":bl,"candidate_artifact":ca,
                "panels":[{"panel":p,"baseline_run":run("base",bl,False),"candidate_run":run("cand",ca,True)}]}
    def pin(self):
        tracks={}
        for t in self.m["tracks"]:
            if t["status"]=="tested":
                tracks[t["scope"]]={"baseline_artifact_sha256":t["baseline_artifact"]["sha256"],"panel_sha256s":[p["panel"]["sha256"]for p in t["panels"]]}
        self.m["benchmark_lock"]=self.save("lock.json",{"schema":SCHEMA,"tracks":tracks})
    def result(self): return Gate(self.root).check(self.m)
    def publish(self):return self.save("manifest.json",self.m)
    def candidate(self,i=0):return self.m["tracks"][i]["panels"][0]["candidate_run"]
    def assert_invalid(self):
        with self.assertRaises((EvidenceError,ValueError,TypeError)):self.result()
    def claims(self,scopes=(),overall=False):self.m["claims"]={"promote_scopes":list(scopes),"promote_release":overall}
    def test_matched_both(self):
        self.claims(("complete_decoder","hybrid_quantum_llm"),True);r=self.result()
        self.assertTrue(r["release_eligible"] and r["promotions_valid"])
    def test_no_lock_descriptive(self):
        self.m.pop("benchmark_lock");r=self.result()
        self.assertTrue(r["evidence_valid"] and r["promotions_valid"]);self.assertFalse(r["release_eligible"])
    def test_unmatched_lock_rejected_claim(self):
        ref=self.m["benchmark_lock"];lock=self.load(ref)
        lock["tracks"]["complete_decoder"]["panel_sha256s"]=["0"*64]
        ref.update(self.save("lock.json",lock));self.claims(("complete_decoder",),True)
        r=self.result();self.assertFalse(r["promotions_valid"]);self.assertIn("overall_release",r["unsupported_promotion_claims"])
    def test_failed_correctness_negative_valid(self):
        ref=self.candidate();v=self.load(ref);v["errors"]["phase_errors"]=1
        self.change(ref,{"correct":99,"failed":1,"errors":v["errors"]})
        r=self.result();self.assertTrue(r["evidence_valid"] and r["promotions_valid"]);self.assertFalse(r["tracks"]["complete_decoder"]["eligible"])
        self.assertEqual(r["tracks"]["complete_decoder"]["panels"][0]["objective_relation"],"better")
    def test_failed_correctness_claim_rejected(self):
        ref=self.candidate();v=self.load(ref);v["errors"]["phase_errors"]=1
        self.change(ref,{"correct":99,"failed":1,"errors":v["errors"]})
        self.claims(("complete_decoder",))
        self.assertFalse(self.result()["promotions_valid"])
    def test_inconsistent_failure_union(self):
        self.change(self.candidate(),{"correct":99,"failed":1});self.assert_invalid()
    def test_bad_samples(self):
        self.change(self.candidate(),{"samples":99,"correct":99});self.assert_invalid()
    def test_unmatched_panel_digest(self):
        self.change(self.candidate(),{"panel_sha256":"0"*64});self.assert_invalid()
    def test_unmatched_conditions(self):
        self.change(self.candidate(),{"conditions_sha256":"0"*64});self.assert_invalid()
    def test_unmatched_dataset(self):
        self.change(self.candidate(),{"dataset_sha256":"0"*64});self.assert_invalid()
    def test_wrong_artifact_link(self):
        self.change(self.candidate(),{"artifact_sha256":self.m["tracks"][0]["baseline_artifact"]["sha256"]});self.assert_invalid()
    def test_tampered_artifact(self):
        path=self.root/self.m["tracks"][0]["candidate_artifact"]["path"];path.write_bytes(b"tampered");self.assert_invalid()
    def test_tampered_panel(self):
        path=self.root/self.m["tracks"][0]["panels"][0]["panel"]["path"];path.write_bytes(b"{}");self.assert_invalid()
    def test_tampered_run_log(self):
        ref=self.load(self.candidate())["execution_evidence"][0];(self.root/ref["path"]).write_text("tamper");self.assert_invalid()
    def test_missing_execution_log(self):
        self.change(self.candidate(),{"execution_evidence":[]});self.assert_invalid()
    def test_synthetic_not_promotable(self):
        self.m["tracks"][0]["evidence_kind"]="synthetic";self.claims(("complete_decoder",),True)
        r=self.result();self.assertFalse(r["promotions_valid"]);self.assertFalse(r["tracks"]["complete_decoder"]["actual_validated"])
    def test_proxy_no_promotion(self):
        self.m["tracks"][1]["evidence_kind"]="proxy"
        self.assertFalse(self.result()["release_eligible"])
    def test_zero_quantum_calls(self):
        ref=self.candidate(1);v=self.load(ref);v["raw"]["quantum_calls"]=0
        self.change(ref,{"raw":v["raw"]});self.claims(("hybrid_quantum_llm",));self.assertFalse(self.result()["promotions_valid"])
    def test_classical_not_hybrid_promotion(self):
        self.change(self.candidate(1),{"model_kind":"classical"});self.assertFalse(self.result()["release_eligible"])
    def test_no_candidate_descriptive(self):
        self.m["tracks"][1]={"scope":"hybrid_quantum_llm","status":"no_candidate","reason":"No model candidate generated"}
        r=self.result();self.assertTrue(r["promotions_valid"] and r["evidence_valid"]);self.assertFalse(r["release_eligible"])
    def test_nontransfer_claim_rejected(self):
        self.m["tracks"][1]={"scope":"hybrid_quantum_llm","status":"nontransfer","reason":"No effect on hybrid model"}
        self.claims(("hybrid_quantum_llm",),True);self.assertFalse(self.result()["promotions_valid"])
    def test_blocked_descriptive(self):
        self.m["tracks"][0]={"scope":"complete_decoder","status":"blocked","reason":"Simulator unavailable"}
        self.assertTrue(self.result()["promotions_valid"]);self.assertFalse(self.result()["release_eligible"])
    def test_kernel_does_not_substitute(self):
        self.m["tracks"][0]={"scope":"complete_decoder","status":"no_candidate","reason":"Only kernel result"}
        self.m["tracks"].append(self.track("kernel"));self.pin()
        self.assertFalse(self.result()["release_eligible"])
    def test_missing_mandatory(self):
        self.m["tracks"].pop();self.assert_invalid()
    def test_duplicate_scope(self):
        self.m["tracks"].append(copy.deepcopy(self.m["tracks"][0]));self.assert_invalid()
    def test_duplicate_panel(self):
        a=self.m["tracks"][0]["panels"];a.append(copy.deepcopy(a[0]));self.assert_invalid()
    def test_same_artifact_not_scope_promotion(self):
        t=self.m["tracks"][0];t["candidate_artifact"]=copy.deepcopy(t["baseline_artifact"])
        self.change(self.candidate(),{"artifact_sha256":t["baseline_artifact"]["sha256"]})
        self.claims(("complete_decoder",));self.assertFalse(self.result()["promotions_valid"])
    def test_bool_is_not_count(self):
        self.change(self.candidate(),{"failed":False});self.assert_invalid()
    def test_model_regresses(self):
        self.change(self.candidate(1),{"correct":89,"failed":11});self.assertFalse(self.result()["release_eligible"])
    def test_tie_no_scope_promotion(self):
        t=self.m["tracks"][0];raw=self.load(t["panels"][0]["baseline_run"])["raw"];self.change(self.candidate(),{"raw":raw})
        self.claims(("complete_decoder",));r=self.result();self.assertFalse(r["promotions_valid"]);self.assertTrue(r["release_eligible"])
    def test_train_panel_not_heldout(self):
        t=self.m["tracks"][0];p=t["panels"][0]["panel"];self.change(p,{"heldout":False})
        for role in ["baseline_run","candidate_run"]: self.change(t["panels"][0][role],{"panel_sha256":p["sha256"]})
        self.pin();self.assertFalse(self.result()["release_eligible"])
    def test_path_escape(self):
        self.m["tracks"][0]["candidate_artifact"]["path"]="../candidate.bin";self.assert_invalid()
    def test_duplicate_json_key(self):
        ref=self.publish();p=self.root/ref["path"];p.write_text('{"schema":"one","schema":"two"}')
        with self.assertRaises(EvidenceError):evaluate(p)
    def test_cli_exit_codes_and_external_hashes(self):
        self.claims(("complete_decoder","hybrid_quantum_llm"),True)
        ref=self.publish();path=self.root/ref["path"];gate=str(Path(__file__).with_name("release_gate.py"))
        def run(*extra):return subprocess.run([sys.executable,"-B",gate,str(path),*extra],capture_output=True,text=True)
        a=run("--expect-manifest-sha256",ref["sha256"],"--expect-lock-sha256",self.m["benchmark_lock"]["sha256"])
        self.assertEqual(a.returncode,0,a.stdout+a.stderr);self.assertTrue(json.loads(a.stdout)["release_eligible"])
        self.assertEqual(run("--expect-lock-sha256","0"*64).returncode,2)
        self.m["tracks"][1]={"scope":"hybrid_quantum_llm","status":"blocked","reason":"unit test"};self.publish()
        self.assertEqual(run().returncode,3)
        (self.root/ref["path"]).write_text("{}");self.assertEqual(run().returncode,2)

if __name__=="__main__":unittest.main(verbosity=2)

