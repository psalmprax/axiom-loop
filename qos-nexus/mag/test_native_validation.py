import copy,json,tempfile,shutil,unittest
from pathlib import Path
from native_validation import native_receipt
from adapter import sha

ROOT=Path(__file__).resolve().parents[2]
MAG=ROOT/"qos-nexus/repos/mag-grav"
SOURCE=ROOT/"qos-nexus/native/scheduler-final-8.json"
PIN="465bf4576bc3a6e9cc944abf7491faefd1cc3177bd1190e2f65d5a36e2ffd920"

class NativeTests(unittest.TestCase):
    def test_exact_native_receipt(self):
        r=native_receipt(SOURCE,PIN,MAG);self.assertTrue(r["passed"]);self.assertTrue(r["candidate_same_as_r4"])
        self.assertEqual(len(r["timings"]),4)
        self.assertTrue(all(x["raw_kernel_replay"] and x["verified_job_ns"]["timing_ledger"]["independent_replayed"] for x in r["timings"]))
    def test_mutated_timing_or_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/SOURCE.name
            for file in ("native_replay.cpp","run_native.py"):shutil.copyfile(SOURCE.parent/file,Path(d)/file)
            row=json.loads(SOURCE.read_text())
            for mutate in [lambda x:x["arms"][0]["verified_job_timings_ns"].__setitem__(0,1),
                           lambda x:x["arms"][0].update(median_ns=1),
                           lambda x:x.update(campaign_id="f"*64),
                           lambda x:x["arms"][0].update(output_sha256="0"*64)]:
                bad=copy.deepcopy(row);mutate(bad);p.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):native_receipt(p,PIN,MAG)
                # Rehashed mutated source still fails independent arithmetic/scope.
                with self.assertRaises(ValueError):native_receipt(p,sha(p),MAG)
if __name__=="__main__":unittest.main()
