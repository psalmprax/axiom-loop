"""Fresh independent bounded tests plus exact persisted-vs-reconstructed evidence."""
import hashlib,json,lzma,unittest
from pathlib import Path
from qiskit_aer import AerSimulator
from topology import HERE,BIN,network,bridge,verify_bridge,template,clifford_words,rotated_geometry
from campaign import read_binary,source
from snapshot import audit_counts
from apedp_dyn.nexus_qec_r10_hardware import verify,verify_bridge as independent,verify_css
from qpu_prepare import plan,analyze
from axiom_gtc.hardware_css_geometry import steane
from faults import certificate
from routed_stim import convert
from hardware import native

class R10(unittest.TestCase):
    def test_exact_native(self):
        _,_,paths,_,_=network()
        for p in paths.values():
            self.assertTrue(verify_bridge(p))
            independent(p,bridge(p))
        self.assertEqual(len(clifford_words()[1]),24)
        for r in (False,True):self.assertTrue(template(r))
        for g in (steane(),rotated_geometry()):
            verify_css(g["n"],g["sx"],g["sz"],g["k"],g["dx"],g["dz"])
        with self.assertRaises((ValueError,AssertionError)):independent([0,1,2],[(0,1),(1,2)])
    def test_artifacts(self):
        E=HERE/"evidence"
        t=json.loads((E/"topology.json").read_text())
        sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
        for row in t["rows"]:
            p=BIN/row["stored_file"];stored=p.read_bytes()
            self.assertEqual(hashlib.sha256(stored).hexdigest(),row["stored_sha256"])
            raw=lzma.decompress(stored) if p.suffix==".xz" else stored
            self.assertEqual(hashlib.sha256(raw).hexdigest(),row["file_sha256"])
            qc=read_binary(p);self.assertEqual(dict(qc.count_ops()),row["native_counts"])
            counts=sim.run(qc,shots=8,seed_simulator=123).result().get_counts()
            a=audit_counts(source(row["name"],row["basis"],row["distance"]),counts)
            self.assertEqual(a["raw_observable_flips"]+a["raw_syndrome_shots"],0)
        s=json.loads((E/"campaign-summary.json").read_text());stored=(E/"campaign.json.xz").read_bytes()
        self.assertEqual(hashlib.sha256(stored).hexdigest(),s["archive"]["archive_sha256"])
        raw=lzma.decompress(stored)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),s["archive"]["raw_sha256"])
        c=json.loads(raw)
        for group in ("rows","counterfactual_grid","live_logical"):
            for r in c[group]:
                if r["certificate"]:verify(r["certificate"]["groups"],r["certificate"]["claim"])
    def test_fresh_fault_certificate_and_plan(self):
        c=convert(read_binary(BIN/"rotated-x3-p0.qpy"),native("x",3))
        cert,_=certificate(c);self.assertTrue(cert["support_matches_dem"])
        self.assertEqual(plan()["total_shots"],12288)
        with self.assertRaises(ValueError):analyze({"0":3},4,"x")
        with self.assertRaises(ValueError):analyze({"0":True},1,"x")
    def test_loop_receipt(self):
        r=json.loads((HERE/"evidence/loop-receipt.json").read_text())
        self.assertEqual(r["actual_completed_evaluations"],18)
        self.assertEqual(r["refused_jobs"],0)
        self.assertEqual(r["resume"]["repeated_work"],0)
        self.assertEqual(r["resume"]["checkpoint_sha256"],r["checkpoint_sha256"])

if __name__=="__main__":unittest.main()
