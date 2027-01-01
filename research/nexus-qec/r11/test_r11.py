"""Fresh cross-repository replay, exact probability forks and admission checks."""
import hashlib,json,lzma,unittest
from pathlib import Path
import numpy as np
import stim
from qiskit_aer import AerSimulator
from async_trial import HERE,BIN,profile,gate_stream,source_path,relax
from campaign import read_binary
from hardware import native
from snapshot import audit_counts
from routed_stim import convert
from faults import signatures
from code_design import scheduled,edges
from axiom_gtc.hardware_mass_bound import projected_locations,quantize,dense_lower,dense_claim
from apedp_dyn.nexus_hardware_r11 import verify_dense_mass,verify_schedule,verify_intervals,verify_linear_optimum
from apedp_dyn.nexus_qec_r10_hardware import verify_css
from admission import assess
from qpu_plan import plan,analyze
from scientia_x.hardware_rank_space import interval,owner
from axiom_gtc.hardware_joint_search import domain,global_rank,inverse_rank

E=HERE/"evidence"
def read(name):return json.loads((E/(name+".json")).read_text())
def sha(b):return hashlib.sha256(b).hexdigest()

class R11(unittest.TestCase):
    def test_manifest_and_native_replay(self):
        for p,want in read("manifest").items():self.assertEqual(sha((HERE/p).read_bytes()),want)
        sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
        for r in read("async")["holdout"]:
            p=BIN/r["qpy"];self.assertEqual(sha(p.read_bytes()),r["qpy_sha256"])
            q=read_binary(p);b=r["basis"];s=native(b,3)
            self.assertEqual(gate_stream(q),gate_stream(read_binary(source_path(r["architecture"],b))))
            a=audit_counts(s,sim.run(q,shots=8,seed_simulator=729).result().get_counts())
            self.assertEqual(a["raw_observable_flips"]+a["raw_syndrome_shots"],0)
        for r in read("codes")["training"]:
            p=BIN/r["stored_file"];raw=lzma.decompress(p.read_bytes())
            self.assertEqual(sha(raw),r["sha256"]);self.assertEqual(sha(p.read_bytes()),r["stored_sha256"])
            c=r["geometry"];verify_css(c["n"],c["sx"],c["sz"],c["k"],c["dx"],c["dz"])
            verify_schedule(c["n"]+len(c["sx"])+len(c["sz"]),edges(c),r["schedule"]["layers"])
            s=scheduled(c,r["basis"],r["schedule"]["layers"]);q=read_binary(p)
            a=audit_counts(s,sim.run(q,shots=8,seed_simulator=729).result().get_counts())
            self.assertEqual(a["raw_observable_flips"]+a["raw_syndrome_shots"],0)
    def test_exact_projected_claims(self):
        for r in read("projected")["rows"]:
            c=convert(read_binary(BIN/f"async-a{r['architecture']}-{r['policy']}-{r['basis']}.qpy"),native(r["basis"],3))
            dec=np.frombuffer(bytes.fromhex(r["decision_hex"]),np.uint8)
            self.assertEqual(sha(dec.tobytes()),r["decision_sha256"])
            for p in r["rows"]:
                locs,_,n,o=signatures(profile(c,p["profile"]));self.assertEqual(o,1)
                q=quantize(projected_locations(locs,n,r["chosen"]),r["scale"])
                m=dense_lower(q,len(r["chosen"])+1,r["scale"])
                self.assertEqual(dense_claim(m,dec,r["scale"]),p["claim"])
                verify_dense_mass(locs,n,r["chosen"],q,dec,r["scale"],p["claim"])
    def test_partition_and_resume(self):
        a=read("geometry");b=read("geometry-resume");d=domain();agents=10**13
        self.assertEqual(a["partition"]["total"],d)
        self.assertEqual(a["checkpoint_sha256"],b["checkpoint_sha256"]);self.assertEqual(b["new_evaluations"],0)
        examples=[]
        for s in (0,1,d%agents-1,d%agents,agents-1):
            lo,hi=interval(d,s);self.assertEqual(owner(d,lo),s);self.assertEqual(owner(d,hi-1),s);examples.append((s,lo,hi))
        self.assertEqual(verify_intervals(d,agents,examples),a["partition"])
        for p in a["panels"].values():
            for c in p["frontier"]:verify_css(c["n"],c["sx"],c["sz"],c["k"],c["dx"],c["dz"])
    def test_proof_gated_admission(self):
        a=read("loop-receipt");b=read("confirm-receipt")
        self.assertEqual(a["state"],"rollback_or_unchanged")
        self.assertEqual(b["state"],"admitted")
        self.assertTrue(assess(b)["admission"])
        for x in (a,b):
            self.assertEqual(x["resume"]["repeated_work"],0)
            self.assertEqual(x["checkpoint_sha256"],x["resume"]["checkpoint_sha256"])
    def test_logical_and_cross_platform(self):
        r=read("logical")
        ed=[(a,b)for a in range(4)for b in range(4)if abs(a-b)==1]
        verify_linear_optimum(4,ed,r["goal"],r["optimal"],r["certificate"]["cycles"],r["certificate"]["gates"])
        for item in r["binaries"]:
            p=BIN/item["file"];self.assertEqual(sha(p.read_bytes()),item["sha256"])
            c=stim.Circuit(p.read_text());self.assertEqual(c.num_observables,4);c.detector_error_model()
            d,o=c.compile_detector_sampler(seed=3111).sample(16,separate_observables=True)
            self.assertFalse(d.any()or o.any())
        for item in read("mesh")["rows"]:
            p=BIN/item["file"];self.assertEqual(sha(p.read_bytes()),item["sha256"])
            c=stim.Circuit(p.read_text());c.detector_error_model()
            d,o=c.compile_detector_sampler(seed=3112).sample(16,separate_observables=True)
            self.assertFalse(d.any()or o.any())
    def test_qpu_is_unsubmitted(self):
        self.assertEqual(plan()["status"],"not submitted");self.assertEqual(plan()["total_shots"],16384)
        with self.assertRaises(ValueError):analyze(1,"x",{"0":1},2,read("projected"))
if __name__=="__main__":unittest.main()
