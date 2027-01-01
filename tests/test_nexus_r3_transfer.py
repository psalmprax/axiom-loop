import os,json,unittest
from pathlib import Path
from axiom_loop.nexus.transfer_r3 import check_rows
from axiom_loop.nexus.orchestrator import pinned_roots,file_sha
OUT=Path(os.environ.get("NEXUS_R3_OUTPUT","nonexistent"))
ROOT=Path(os.environ.get("NEXUS_REPO_ROOT","nonexistent"))
@unittest.skipUnless((OUT/"study-308.json").is_file() and ROOT.is_dir(),"full R3 run required")
class TransferTests(unittest.TestCase):
    def test_exact_handoff_and_preserved_evidence(self):
        r=json.loads((OUT/"study-308.json").read_bytes())["result"]
        p=json.loads((OUT/"study-306.json").read_bytes())["result"]
        a=OUT/"study-artifacts/stem_r3"/p["artifact"]
        self.assertEqual(file_sha(a),r["artifact_sha256"])
        x=check_rows(pinned_roots(ROOT),json.loads(a.read_bytes()))
        self.assertEqual(x["counts"],r["counts"])
        self.assertEqual(x["counts"]["admitted"],p["totals"]["r3"]["admitted"])
        self.assertEqual(x["counts"]["exact_guarded"],x["counts"]["admitted"])
        self.assertEqual(x["counts"]["linked_receipts"],len(x["rows"]))
        self.assertEqual(x["counts"]["injected_hole_refused"],len(x["rows"]))
