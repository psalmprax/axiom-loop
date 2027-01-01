from __future__ import annotations
from dataclasses import replace
import tempfile,unittest,sqlite3
from pathlib import Path
from qos100k.oslayer.test_runtime import RuntimeTests,circuit,registry,BasisBackend,CancelBackend
from qos100k.oslayer import Runtime,Quotas
try:
    from .runtime_r2 import RuntimeR2,stream_hash,same_descriptor
except ImportError:
    from runtime_r2 import RuntimeR2,stream_hash,same_descriptor
from qos100k.oslayer.ir import parse,digest,canonical

class ReusedR1Tests(RuntimeTests):
    def rt(self,**kwargs):return RuntimeR2(self.db,registry=kwargs.pop("registry",self.reg),**kwargs)

class TamperDuringExecution(BasisBackend):
    name="tamper-during-execution-r2-test"
    def execute(self,circuit,shots,seed):
        a=super().execute(circuit,shots,seed);self.mutate();return a

class R2Tests(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory();self.root=Path(self.d.name)
    def tearDown(self):self.d.cleanup()
    def test_exact_r1_identity_and_seed(self):
        a=Runtime(self.root/"r1.db",registry=registry());b=RuntimeR2(self.root/"r2.db",registry=registry())
        c=circuit(100000);args=dict(backend=BasisBackend.name,shots=13,batch_size=4,seed=52136)
        x=a.submit("sam",c,**args);y=b.submit("sam",c,**args)
        assert a.status("sam",x)["request_sha256"]==b.status("sam",y)["request_sha256"]
        self.assertEqual(a.run("sam",x)["state"],"SUCCEEDED");self.assertEqual(b.run("sam",y)["state"],"SUCCEEDED")
        u=a.receipt("sam",x);v=b.receipt("sam",y)
        self.assertEqual(u["request"],v["request"]);self.assertEqual(u["request_sha256"],v["request_sha256"])
        self.assertEqual(u["batch_digest_root"],v["batch_digest_root"]);self.assertEqual(u["batches"],v["batches"])
        self.assertEqual(b.work["execution_circuit_parses"],1);self.assertEqual(b.work["execution_circuit_reuses"],3)
    def test_namespace_content_privacy(self):
        r=RuntimeR2(self.root/"r2.db",registry=registry());ir=circuit();args=dict(backend=BasisBackend.name,shots=1)
        a=r.submit("a",ir,**args);r.submit("a",ir,**args);b=r.submit("b",ir,**args)
        self.assertEqual(r.storage_metrics("a")["unique_circuits"],1)
        self.assertEqual(r.storage_metrics("b")["unique_circuits"],1)
        with r.connect()as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM circuits").fetchone()[0],2)
        with self.assertRaises(KeyError):r.receipt("a",b)
        with self.assertRaises(KeyError):r.status("b",a)
    def test_corrupt_blob_refused_even_duplicate(self):
        r=RuntimeR2(self.root/"r2.db",registry=registry());ir=circuit();args=dict(backend=BasisBackend.name,shots=1)
        j=r.submit("a",ir,**args)
        with r.connect(True)as db:
            x=db.execute("SELECT data FROM circuits").fetchone()[0]
            corrupted=bytes([x[0]^1])+x[1:];db.execute("UPDATE circuits SET data=?",(corrupted,))
        for f in (r.status,r.receipt,r.audit,r.run):
            with self.assertRaises(ValueError):f("a",j)
        with self.assertRaises(ValueError):r.submit("a",ir,**args)
    def test_inflight_corruption_prevents_commit(self):
        bad=TamperDuringExecution();r=RuntimeR2(self.root/"r2.db",registry=registry(bad))
        j=r.submit("a",circuit(),backend=bad.name,shots=1)
        def mutate():
            with r.connect(True)as db:
                x=db.execute("SELECT data FROM circuits").fetchone()[0];db.execute("UPDATE circuits SET data=?",(bytes([x[0]^1])+x[1:],))
        bad.mutate=mutate
        with self.assertRaises(ValueError):r.run("a",j)
        with r.connect()as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM batches").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT state FROM jobs").fetchone()[0],"FAILED")
    def test_dedup_quota_atomicity_and_r1_rejection(self):
        c={"version":"qos.circuit.v1","qubits":100000,"gates":[["X",i]for i in range(1000)],"measure":[0]}
        raw=parse(c).canonical_bytes
        q=replace(Quotas(),max_total_payload_bytes=len(raw)+1400)
        r=RuntimeR2(self.root/"r2.db",registry=registry(),quotas=q);args=dict(backend=BasisBackend.name,shots=1)
        r.submit("a",c,**args);r.submit("a",c,**args)
        with self.assertRaises(OverflowError):r.submit("b",c,**args)
        with r.connect()as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM circuits").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],2)
        a=Runtime(self.root/"r1.db",registry=registry())
        with self.assertRaises(ValueError):RuntimeR2(a.db,registry=registry())
        with self.assertRaises(ValueError):Runtime(r.db,registry=registry(),quotas=q)
    def test_structural_exact_and_width_metadata(self):
        c=parse(circuit());x=c.json();self.assertTrue(same_descriptor(x,c));x["gates"][0][1]=False;self.assertFalse(same_descriptor(x,c))
        r=RuntimeR2(self.root/"r2.db",registry=registry());j=r.submit("a",c.json(),backend=BasisBackend.name,shots=1)
        with r.connect(True)as db:db.execute("UPDATE jobs SET qubits=1 WHERE id=?",(j,))
        with self.assertRaises(ValueError):r.run("a",j)

if __name__=="__main__":unittest.main()
