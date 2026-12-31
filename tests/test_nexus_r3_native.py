import os,json,unittest
from pathlib import Path
from axiom_loop.nexus.quantum_r3 import check_receipt
OUT=Path(os.environ.get("NEXUS_R3_NATIVE_OUTPUT","nonexistent"))
@unittest.skipUnless((OUT/"study-304.json").is_file(),"private artifact study excluded from public CI")
class NativeComponentTests(unittest.TestCase):
    def test_scoped_component(self):
        r=json.loads((OUT/"study-304.json").read_bytes())["result"]
        a=check_receipt(r,OUT/"study-artifacts/quantum_r3")
        self.assertEqual(a["steps"],1536)
        self.assertEqual(a["nonunit_steps"],0)
        self.assertEqual(a["explicit_singular_collision_controls"],51)
        self.assertEqual(a["naive_live_bits"],900)
        self.assertFalse(r["complete_decoder"])
        self.assertFalse(r["admitted"])
