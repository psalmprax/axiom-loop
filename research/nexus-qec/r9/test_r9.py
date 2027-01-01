import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from qiskit import qpy
from qiskit.quantum_info import PTM,Operator
from qiskit.circuit.library import ECRGate
from qiskit_aer import AerSimulator
from qiskit_aer.noise import thermal_relaxation_error
import stim

from hardware import PROFILES,Profile,native,physical,thermal_pauli,projected_resources,upper95,experiment
from export import BIN,digest,flattened_hash,qiskit_circuit,verify_large
from snapshot import build_target,check_target,audit_counts,timed_idle,EXCLUDED_QUBITS,metadata
from routed_stim import convert


class R9(unittest.TestCase):
    def test_thermal_against_independent_aer(self):
        for p in PROFILES:
            for t in (p.h_ns,p.cx_ns,p.measure_ns,p.reset_ns):
                px,py,pz=thermal_pauli(t,p.t1_ns,p.t2_ns)
                ptm=PTM(thermal_relaxation_error(p.t1_ns,p.t2_ns,t)).data
                np.testing.assert_allclose(np.diag(ptm).real,[1,1-2*(py+pz),1-2*(px+pz),1-2*(px+py)],atol=1e-12)
        with self.assertRaises(ValueError):thermal_pauli(100,50,101)
        with self.assertRaises(ValueError):thermal_pauli(-1,100,100)
        bad=Profile("bad",100,201,1,1,1,1,0,0,0,0)
        with self.assertRaises(ValueError):bad.validate()

    def test_duration_and_detector_identity(self):
        for d in (3,5,7,9):
            for b in "xz":
                src=native(b,d)
                c,res=physical(src,PROFILES[1])
                self.assertEqual(res["duration_ns"],projected_resources(d,PROFILES[1],b)["duration_ns"])
                self.assertEqual(c.num_measurements,src.num_measurements)
                c.without_noise().detector_error_model()
        # A tiny corrupting noise control must produce logical failures.
        r=experiment("x",3,PROFILES[-1],256,2717)
        self.assertGreater(r["failures"],0)
        self.assertGreater(upper95(0,32768),0)

    def test_small_binary_roundtrip_and_aer(self):
        sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
        for d in (3,5,7):
            for b in "xz":
                s=native(b,d)
                qc,_=qiskit_circuit(s)
                with (BIN/f"{b}{d}.qpy").open("rb") as f:actual,=qpy.load(f)
                self.assertEqual(qc,actual)
                self.assertEqual(stim.Circuit.from_file(BIN/f"{b}{d}.stim"),s)
                if d==3:
                    counts=sim.run(actual,shots=128,seed_simulator=29).result().get_counts()
                    a=audit_counts(s,counts);self.assertEqual(a["raw_observable_flips"],0)
                    self.assertEqual(a["raw_syndrome_shots"],0)
        self.assertEqual(flattened_hash(native("x",3)),hashlib.sha256(str(native("x",3).flattened()).encode()).hexdigest())

    def test_snapshot_and_routed_semantics(self):
        # Independent exact matrix equivalence of the Clifford ECR lowering,
        # modulo a global phase.
        from qiskit import QuantumCircuit
        q=QuantumCircuit(2);q.s(0);q.sx(1);q.cx(0,1);q.x(0)
        self.assertTrue(Operator(q).equiv(Operator(ECRGate())))
        self.assertEqual(EXCLUDED_QUBITS,{6,84,92})
        self.assertEqual(metadata()["admitted_ecr_links"],134)
        target=build_target()
        for b in "xz":
            src=native(b,3)
            f=BIN/f"sherbrooke-{b}3.qpy"
            with f.open("rb") as h:qc,=qpy.load(h)
            self.assertTrue(check_target(qc,target))
            c=convert(qc,src);c.without_noise().detector_error_model()
            d,o=c.without_noise().compile_detector_sampler(seed=19).sample(128,separate_observables=True)
            self.assertFalse(d.any());self.assertFalse(o.any())
            _,r=timed_idle(qc,False);self.assertGreater(r["idle_active_wire_ns"],0)

    def test_large_archive_compact_identity(self):
        for b in "xz":
            actual=verify_large(b,False)
            frozen=json.loads((Path(__file__).parent/"evidence"/f"{b}-large.json").read_text())
            self.assertTrue(frozen.pop("full_flattened_hash_checked"))
            actual.pop("full_flattened_hash_checked")
            self.assertEqual(actual,frozen)


if __name__=="__main__":
    unittest.main()
