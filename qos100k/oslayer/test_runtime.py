from __future__ import annotations
import json,tempfile,threading,unittest,sqlite3
from pathlib import Path
from dataclasses import replace
from .runtime import Runtime,Quotas
from .backends import Registry,BasisBackend
from .ir import parse,digest,VERSION

def circuit(n=8):
    return {"version":VERSION,"qubits":n,"gates":[["X",0],["X",1],["CCX",0,1,n-1],["CZ",0,n-1]],"measure":[n-1,0,1]}

def registry(*backends):
    r=Registry();r.register(BasisBackend())
    for b in backends:r.register(b)
    return r
class CancelBackend(BasisBackend):
    name="cancel-reference-test"
    def execute(self,circuit,shots,seed):
        result=super().execute(circuit,shots,seed)
        self.callback()
        return result
class WrongBackend(BasisBackend):
    name="wrong-reference-test"
    def execute(self,circuit,shots,seed):
        r=super().execute(circuit,shots,seed);r["measurement_sha256"]="0"*64;return r
class MutableBackend(BasisBackend):
    name="mutable-reference-test"
    def execute(self,circuit,shots,seed):
        r=super().execute(circuit,shots,seed);circuit["gates"].clear();return r
class BadEstimate(BasisBackend):
    name="bad-estimate"
    def estimate(self,circuit,shots):return {"memory_bytes":True,"work_units":1}
class SlowBackend(BasisBackend):
    name="slow-reference-test"
    def execute(self,circuit,shots,seed):
        self.started.set()
        if not self.release.wait(10):raise RuntimeError("test timed out")
        return super().execute(circuit,shots,seed)

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory();self.db=Path(self.dir.name)/"jobs.sqlite3"
        self.reg=registry()
    def tearDown(self):self.dir.cleanup()
    def rt(self,**kwargs):return Runtime(self.db,registry=kwargs.pop("registry",self.reg),**kwargs)
    def submit(self,r,c=None,**kwargs):
        return r.submit("sam",c or circuit(),backend=kwargs.pop("backend","basis-exact-v1"),shots=kwargs.pop("shots",17),seed=kwargs.pop("seed",123),batch_size=kwargs.pop("batch_size",7),**kwargs)
    def test_ir_immutable_and_width(self):
        r=self.rt();c=circuit(100000);j=self.submit(r,c);c["gates"].clear()
        s=r.run("sam",j);self.assertEqual((s["state"],s["completed_shots"]),("SUCCEEDED",17))
        rec=r.receipt("sam",j);self.assertEqual(rec["request"]["circuit"]["qubits"],100000)
        self.assertTrue(rec["complete_and_verified"]and rec["all_independently_verified"])
        self.assertEqual(rec["batches"][0]["result"]["metrics"]["basis_phase_parity"],1)
        self.assertEqual(rec["batches"][0]["result"]["counts"],{"111":7})
        self.assertTrue(r.audit("sam",j,replay=True,expected_event_head=rec["event_head_sha256"])["passed"])
    def test_resume_and_deterministic_digest(self):
        r=self.rt();j=self.submit(r)
        self.assertEqual(r.run("sam",j,max_batches=1)["state"],"QUEUED")
        r2=self.rt();self.assertEqual(r2.status("sam",j)["completed_shots"],7)
        self.assertEqual(r2.run("sam",j)["state"],"SUCCEEDED")
        j2=self.submit(r2);r2.run("sam",j2)
        a,b=r2.receipt("sam",j),r2.receipt("sam",j2)
        self.assertEqual(a["request_sha256"],b["request_sha256"])
        self.assertEqual(a["batch_digest_root"],b["batch_digest_root"])
        self.assertEqual([x["seed"]for x in a["batches"]],[x["seed"]for x in b["batches"]])
        self.assertEqual(len(set(x["seed"]for x in a["batches"])),3)
        self.assertEqual(r2.run("sam",j)["committed_batches"],3)
    def test_namespace_isolation(self):
        r=self.rt();j=self.submit(r)
        for f in (r.status,r.cancel,r.run,r.receipt,r.audit,r.recover_stale):
            with self.assertRaises(KeyError):f("other",j)
        self.assertEqual(r.status("sam",j)["state"],"QUEUED")
    def test_cancel_before_and_between(self):
        b=CancelBackend();r=self.rt(registry=registry(b))
        j=self.submit(r);self.assertEqual(r.cancel("sam",j),"CANCELLED")
        self.assertEqual(r.run("sam",j)["completed_shots"],0)
        self.assertTrue(r.audit("sam",j)["passed"])
        j2=self.submit(r,backend=b.name)
        b.callback=lambda:None
        self.assertEqual(r.run("sam",j2,max_batches=1)["completed_shots"],7)
        b.callback=lambda:r.cancel("sam",j2)
        s=r.run("sam",j2);self.assertEqual((s["state"],s["completed_shots"]),("CANCELLED",7))
        self.assertTrue(r.audit("sam",j2,replay=True)["passed"])
    def test_validation_controls(self):
        r=self.rt()
        for bad in ([["X",True]],[["CX",0,0]],[["CCX",0,1,8]],[["H",0]],[["M",0,1]],[["BOGUS",0]]):
            c=circuit();c["gates"]=bad
            with self.assertRaises(ValueError):self.submit(r,c)
        for n in (100001,0,True):
            c=circuit();c["qubits"]=n
            with self.assertRaises(ValueError):self.submit(r,c)
        c=circuit();c["measure"]=[0,0]
        with self.assertRaises(ValueError):self.submit(r,c)
        with self.assertRaises(ValueError):self.submit(r,shots=True)
        with self.assertRaises(ValueError):self.submit(r,backend="missing")
    def test_batch_verification_and_mutation_fail_closed(self):
        r=self.rt(registry=registry(WrongBackend(),MutableBackend()))
        for name in (WrongBackend.name,MutableBackend.name):
            j=self.submit(r,backend=name);s=r.run("sam",j)
            self.assertEqual((s["state"],s["committed_batches"]),("FAILED",0))
            self.assertTrue(r.audit("sam",j)["passed"])
        j=self.submit(r,backend=WrongBackend.name,require_verified=False)
        self.assertEqual(r.run("sam",j)["state"],"SUCCEEDED")
        self.assertFalse(r.receipt("sam",j)["complete_and_verified"])
        self.assertTrue(r.audit("sam",j,replay=True)["passed"])
    def test_quota_policy_and_result_limits(self):
        q=replace(Quotas(),max_jobs=2,max_active_per_namespace=1,max_batch_result_bytes=100)
        r=self.rt(quotas=q);j=self.submit(r)
        with self.assertRaises(OverflowError):self.submit(r)
        s=r.run("sam",j);self.assertEqual(s["state"],"FAILED");self.assertEqual(s["committed_batches"],0)
        j=self.submit(r);r.cancel("sam",j)
        with self.assertRaises(OverflowError):self.submit(r)
        with self.assertRaises(ValueError):self.rt()
    def test_estimate_and_total_running_lease(self):
        b=SlowBackend();b.started=threading.Event();b.release=threading.Event()
        q=replace(Quotas(),max_running=1,max_total_qubits_running=100000)
        r=self.rt(quotas=q,registry=registry(b,BadEstimate()))
        with self.assertRaises(ValueError):self.submit(r,backend=BadEstimate.name)
        a=self.submit(r,circuit(100000),backend=b.name,shots=1);z=self.submit(r,circuit(100000),shots=1)
        states=[];worker=threading.Thread(target=lambda:states.append(r.run("sam",a)));worker.start()
        self.assertTrue(b.started.wait(10))
        try:
            with self.assertRaises(OverflowError):r.run("sam",z)
            with self.assertRaises(RuntimeError):r.run("sam",a)
        finally:b.release.set();worker.join(10)
        self.assertEqual(states[0]["state"],"SUCCEEDED")
        self.assertEqual(r.run("sam",z)["state"],"SUCCEEDED")
    def test_stale_recovery(self):
        r=self.rt();j=self.submit(r);token=r._claim("sam",j)
        with self.assertRaises(ValueError):r.recover_stale("sam",j)
        with r.connect(True) as db:db.execute("UPDATE jobs SET expires_ns=0 WHERE id=?",(j,))
        # Expiry must be a positive past timestamp; zero is invalid metadata.
        with r.connect(True) as db:db.execute("UPDATE jobs SET expires_ns=1 WHERE id=?",(j,))
        self.assertEqual(r.recover_stale("sam",j),"QUEUED")
        with r.connect() as db:
            with self.assertRaises(RuntimeError):r._check_lease(r._job(db,"sam",j),token)
        self.assertEqual(r.run("sam",j)["state"],"SUCCEEDED")
        self.assertTrue(r.audit("sam",j,replay=True)["passed"])
    def test_tamper_detection(self):
        r=self.rt();j=self.submit(r);r.run("sam",j)
        self.assertTrue(r.audit("sam",j)["passed"])
        with self.assertRaises(ValueError):r.audit("sam",j,expected_event_head="0"*64)
        with r.connect(True) as db:
            db.execute("UPDATE batches SET result_sha=? WHERE job_id=? AND idx=0",("0"*64,j))
        with self.assertRaises(ValueError):r.audit("sam",j)
        j2=self.submit(r);r.run("sam",j2)
        with r.connect(True) as db:db.execute("UPDATE events SET event_sha=? WHERE job_id=? AND seq=0",("0"*64,j2))
        with self.assertRaises(ValueError):r.audit("sam",j2)
        j3=self.submit(r)
        with r.connect(True) as db:db.execute("UPDATE jobs SET request_sha=? WHERE id=?",("0"*64,j3))
        with self.assertRaises(ValueError):r.run("sam",j3)
        j4=self.submit(r)
        with r.connect(True) as db:db.execute("UPDATE jobs SET state='RUNNING' WHERE id=?",(j4,))
        with self.assertRaises(ValueError):r.audit("sam",j4)
    def test_registry_configuration_drift(self):
        b=BasisBackend();z=Registry();z.register(b);r=self.rt(registry=z);j=self.submit(r)
        b.dependency_identity="mutated in same registry"
        with self.assertRaises(ValueError):r.run("sam",j)
        self.assertEqual(r.status("sam",j)["state"],"QUEUED")
    def test_dependency_identity_pinned(self):
        r=self.rt();j=self.submit(r)
        b=BasisBackend();b.dependency_identity="different";z=Registry();z.register(b)
        r2=self.rt(registry=z)
        with self.assertRaises(ValueError):r2.run("sam",j)

if __name__=="__main__":unittest.main()
