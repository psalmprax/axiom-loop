"""Actual core/R2 integration, restart, refusal, tamper and portfolio evolution."""
from pathlib import Path
import tempfile,unittest,sqlite3,threading,copy
from dataclasses import replace
from qos100k.oslayer.runtime import Quotas
from qos100k.oslayer.backends import Registry,BasisBackend
from qos100k.oslayer.ir import digest,VERSION
try:
    from .auto_runtime import AutoRuntime,CheckpointEngine,R3MeasurementRuntime
except ImportError:
    from auto_runtime import AutoRuntime,CheckpointEngine,R3MeasurementRuntime

def source():
    return {"version":VERSION,"qubits":6,"gates":[["X",0],["X",1],["CCX",0,1,2],["CCX",0,1,3],["CCX",0,1,2],["CCX",0,1,3],["X",5],["X",5]],"measure":[0,1,2,3,4,5]}
def wrong_candidate(c):
    # Looks cheaper, but changes real output on dirty basis states.
    return {**c,"gates":[]}
def nochange(c):return c
def registry():
    r=Registry();r.register(BasisBackend());return r

class AutoTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=self.root/"jobs.db";self.checkpoints=self.root/"checkpoints"
    def tearDown(self):self.tmp.cleanup()
    def rt(self,engine=None,quotas=Quotas()):
        r=R3MeasurementRuntime(self.db,registry=registry(),quotas=quotas)
        return AutoRuntime(self.db,self.checkpoints,runtime=r,engine=engine)
    def submit(self,r,c=None,**kwargs):
        return r.submit("sam",c or source(),backend="basis-exact-v1",shots=7,batch_size=3,seed=192,**kwargs)

    def test_real_pause_resume_and_exact_dispatch(self):
        r=self.rt();c=source();j=self.submit(r,c);c["gates"].clear()
        s=r.run("sam",j,max_new_passes=1);self.assertEqual(s["state"],"PAUSED")
        p=r.receipt("sam",j);self.assertEqual(len(p["selection"]["records"]),1)
        with self.assertRaises(ValueError):r.dispatch("sam",j)
        r=self.rt();s=r.run("sam",j,max_new_passes=64);self.assertEqual(s["state"],"VERIFIED")
        rec=r.receipt("sam",j);self.assertEqual(rec["selection"]["records"][:1],p["selection"]["records"])
        self.assertTrue(r.audit("sam",j,reverify=True,expected_event_head=rec["event_head_sha256"])["selection_reverified"])
        d=r.dispatch("sam",j);self.assertEqual(d["measurement"]["state"],"QUEUED")
        x=d["measurement"]["job_id"];self.assertTrue(r.dispatch("sam",j)["idempotent"])
        self.assertEqual(r.dispatch("sam",j)["measurement"]["job_id"],x)
        self.assertEqual(r.runtime.run("sam",x)["state"],"SUCCEEDED")
        cand=r.runtime.receipt("sam",x)["request"]["circuit"]
        # Direct optimized R2 submission has the identical logical job request,
        # deterministic seeds, per-batch results and verification bytes.
        direct=r.runtime.submit("sam",cand,backend="basis-exact-v1",shots=7,batch_size=3,seed=192)
        r.runtime.run("sam",direct)
        self.assertEqual(r.runtime.receipt("sam",x)["batch_digest_root"],r.runtime.receipt("sam",direct)["batch_digest_root"])
        baseline=r.runtime.submit("sam",source(),backend="basis-exact-v1",shots=7,batch_size=3,seed=192);r.runtime.run("sam",baseline)
        a,b=r.runtime.receipt("sam",baseline),r.runtime.receipt("sam",x)
        self.assertEqual([z["result"]["measurement_sha256"]for z in a["batches"]],[z["result"]["measurement_sha256"]for z in b["batches"]])
        self.assertLess(len(cand["gates"]),len(source()["gates"]))
        with r.runtime.connect()as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],3)

    def test_auto_submit_and_no_win(self):
        r=self.rt();q={"version":VERSION,"qubits":2,"gates":[["X",0]],"measure":[0,1]}
        a=r.auto_submit("sam",q,backend="basis-exact-v1",shots=1,max_seconds=60)
        self.assertEqual(a["optimizer"]["state"],"DISPATCHED");self.assertEqual(a["measurement"]["state"],"QUEUED")
        rec=r.receipt("sam",a["optimizer"]["optimizer_job_id"])
        self.assertEqual(rec["events"][-1]["payload"]["route"],"verified-incumbent-no-improvement")
        self.assertEqual(r.runtime.run("sam",a["measurement"]["job_id"])["state"],"SUCCEEDED")

    def test_budget_and_explicit_extension(self):
        r=self.rt();j=self.submit(r,max_rounds=1)
        self.assertEqual(r.run("sam",j)["state"],"BUDGET")
        with self.assertRaises(ValueError):r.dispatch("sam",j,allow_verified_best=True)
        a=r.adopt("sam",j,max_rounds=4);new=a["optimizer_job_id"]
        with self.assertRaises(ValueError):r.dispatch("sam",new,allow_verified_best=True)
        self.assertEqual(r.run("sam",new)["state"],"VERIFIED")
        self.assertEqual(r.receipt("sam",new)["selection"]["records"][:1],r.receipt("sam",j)["selection"]["records"])
        self.assertEqual(r.dispatch("sam",new)["measurement"]["state"],"QUEUED")
        self.assertEqual(r.status("sam",j)["state"],"BUDGET")

    def test_portfolio_upgrade_preserves_history(self):
        core=CheckpointEngine().module
        old_engine=CheckpointEngine(registry=core.default_registry()[:1])
        r=self.rt(old_engine);j=self.submit(r)
        s=r.run("sam",j);self.assertEqual(s["state"],"VERIFIED")
        old=r.receipt("sam",j)["selection"];prior_best=old["best_sha256"]
        self.assertNotEqual(old_engine.identity(),CheckpointEngine().identity())
        new=self.rt()
        with self.assertRaises(ValueError):new.dispatch("sam",j)
        a=new.adopt("sam",j,max_rounds=5);x=a["optimizer_job_id"]
        self.assertTrue(a["upgrade_pending"]);self.assertEqual(a["best_sha256"],prior_best)
        with self.assertRaises(ValueError):new.dispatch("sam",x,allow_verified_best=True)
        with self.assertRaises(ValueError):new.audit("sam",x,reverify=True)
        st=new.run("sam",x);self.assertEqual(st["state"],"VERIFIED");self.assertFalse(st["upgrade_pending"])
        proof=new.receipt("sam",x)["selection"];self.assertEqual(proof["records"][:len(old["records"])],old["records"])
        self.assertGreater(len(proof["records"]),len(old["records"]))
        self.assertEqual(new.dispatch("sam",x)["measurement"]["state"],"QUEUED")

    def test_refused_pass_never_dispatch(self):
        core=CheckpointEngine().module
        bad=core.Pass("bad","1",wrong_candidate)
        e=CheckpointEngine(registry=[bad]);r=self.rt(e);j=self.submit(r)
        s=r.run("sam",j);self.assertEqual(s["state"],"BUDGET")
        self.assertTrue(r.receipt("sam",j)["selection"]["blocked_passes"])
        with self.assertRaises(ValueError):r.dispatch("sam",j,allow_verified_best=True)
        # PAUSED with earlier blocked pass also must not use verified-best override.
        good=core.Pass("noop","1",nochange)
        with tempfile.TemporaryDirectory()as d:
            rr=AutoRuntime(Path(d)/"jobs.db",Path(d)/"cp",engine=CheckpointEngine(registry=[bad,good]))
            x=rr.submit("sam",source(),backend="basis-exact-v1",shots=1)
            self.assertEqual(rr.run("sam",x,max_new_passes=1)["state"],"PAUSED")
            with self.assertRaises(ValueError):rr.dispatch("sam",x,allow_verified_best=True)

    def test_explicit_paused_verified_best(self):
        r=self.rt();j=self.submit(r);self.assertEqual(r.run("sam",j,max_new_passes=1)["state"],"PAUSED")
        a=r.dispatch("sam",j,allow_verified_best=True)
        self.assertEqual(a["measurement"]["state"],"QUEUED")
        self.assertEqual(r.receipt("sam",j)["events"][-1]["payload"]["optimizer_state"],"paused")

    def test_checkpoint_tamper_no_dispatch(self):
        r=self.rt();j=self.submit(r);r.run("sam",j)
        with r.runtime.connect()as db:row=r._row(db,"sam",j);p=r._jobpath(j,row["checkpoint_file"])
        with p.open("ab")as f:f.write(b"alter")
        for f in (r.status,r.dispatch,r.audit,r.run):
            with self.assertRaises(ValueError):f("sam",j)
        with r.runtime.connect()as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],0)

    def test_receipt_source_event_and_namespace_tamper(self):
        r=self.rt();j=self.submit(r);r.run("sam",j)
        for f in (r.status,r.dispatch,r.audit,r.run,r.cancel,r.receipt,r.adopt):
            with self.assertRaises(KeyError):f("other",j)
        with r.runtime.connect(True)as db:db.execute("UPDATE optimizer_jobs SET receipt_sha=? WHERE id=?",("0"*64,j))
        with self.assertRaises(ValueError):r.dispatch("sam",j)
        # Separate job, same source blob, valid new checkpoint; tamper event.
        x=self.submit(r);r.run("sam",x)
        with r.runtime.connect(True)as db:db.execute("UPDATE optimizer_events SET event_sha=? WHERE job_id=? AND seq=0",("0"*64,x))
        with self.assertRaises(ValueError):r.dispatch("sam",x)
        with r.runtime.connect(True)as db:
            row=db.execute("SELECT data FROM circuits WHERE namespace='sam' AND sha=?",(digest(source()),)).fetchone()
            raw=row[0];db.execute("UPDATE circuits SET data=? WHERE namespace='sam' AND sha=?",(bytes([raw[0]^1])+raw[1:],digest(source())))
        with self.assertRaises(ValueError):r.status("sam",j)

    def test_unsupported_and_cancel(self):
        r=self.rt()
        c=source();c["gates"].append(["H",0])
        with self.assertRaises(ValueError):self.submit(r,c)
        j=self.submit(r);self.assertEqual(r.cancel("sam",j),"CANCELLED");self.assertEqual(r.run("sam",j)["state"],"CANCELLED")
        with self.assertRaises(ValueError):r.dispatch("sam",j)
        self.assertTrue(r.audit("sam",j)["passed"])

    def test_dispatch_quota_atomicity(self):
        q=replace(Quotas(),max_jobs=1);r=self.rt(quotas=q)
        existing=r.runtime.submit("sam",source(),backend="basis-exact-v1",shots=1)
        j=self.submit(r);r.run("sam",j)
        with self.assertRaises(OverflowError):r.dispatch("sam",j)
        self.assertEqual(r.status("sam",j)["state"],"VERIFIED")
        with r.runtime.connect()as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],1)
            self.assertIsNone(r._row(db,"sam",j)["dispatch_job_id"])

    def test_stale_worker_isolated_attempt(self):
        r=self.rt();j=self.submit(r)
        # Claim then simulate process death before any committed proof.
        token,m,s,prev,best,attempt=r._claim("sam",j,1,60)
        with r.runtime.connect(True)as db:db.execute("UPDATE optimizer_jobs SET expires_ns=1 WHERE id=?",(j,))
        self.assertEqual(r.recover_stale("sam",j),"QUEUED")
        # Old attempt remains distinct; new worker resumes safe state.
        new=r._claim("sam",j,1,60);self.assertNotEqual(attempt,new[-1])
        with r.runtime.connect()as db:
            with self.assertRaises(RuntimeError):r._lease(r._row(db,"sam",j),token)
        with r.runtime.connect(True)as db:db.execute("UPDATE optimizer_jobs SET expires_ns=1 WHERE id=?",(j,))
        r.recover_stale("sam",j)
        self.assertEqual(r.run("sam",j)["state"],"VERIFIED")
        self.assertTrue(r.audit("sam",j,reverify=True)["passed"])

if __name__=="__main__":unittest.main()
