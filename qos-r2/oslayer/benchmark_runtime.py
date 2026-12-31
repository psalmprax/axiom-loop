"""Cold-process comparison of R1 vs R2 storage and exact job results."""
from pathlib import Path
import argparse,gzip,json,os,random,subprocess,sys,tempfile,time
from dataclasses import replace
from qos100k.oslayer.runtime import Runtime,Quotas
from qos100k.oslayer import ir as ir_mod, runtime as rt_mod, backends as be_mod
try:
    from .runtime_r2 import RuntimeR2
    from . import runtime_r2 as r2_mod
except ImportError:
    from runtime_r2 import RuntimeR2
    import runtime_r2 as r2_mod

def fixture(name,root):
    n=100000
    if name=="ghz":
        return {"version":"qos.circuit.v1","qubits":n,"gates":[["H",0]]+[["CX",i,i+1]for i in range(n-1)],"measure":list(range(n))}, "stabilizer-stim-v1",dict(shots=16,batch_size=8,seed=52136)
    p=root/"compiler/output/primary-v2-optimized.json.gz"
    c=json.load(gzip.open(p,"rb"));proof=json.load(open(root/"compiler/output/primary-v2-receipt.json"))
    assert ir_mod.digest(c)==proof["v2_sha256"]
    rng=random.Random(826174);prep=[["X",q]for q in range(n)if rng.getrandbits(1)]
    c["gates"]=prep+c["gates"];c["measure"]=list(range(n))
    return c,"basis-exact-v1",dict(shots=2,batch_size=1,seed=52136)

def instrument():
    count={"canonical_calls":0,"canonical_bytes":0,"parse_calls":0,"parse_gate_rows":0}
    original_c=ir_mod.canonical;original_p=ir_mod.parse
    def canon(x):
        b=original_c(x);count["canonical_calls"]+=1;count["canonical_bytes"]+=len(b);return b
    def parse(x):
        count["parse_calls"]+=1
        if type(x)is dict and type(x.get("gates"))is list:count["parse_gate_rows"]+=len(x["gates"])
        return original_p(x)
    for m in (ir_mod,rt_mod,be_mod,r2_mod):
        m.canonical=canon;m.parse=parse
    return count

def worker(which,name,root,out):
    cls=Runtime if which=="r1" else RuntimeR2
    c,backend,args=fixture(name,root);source_hash=ir_mod.digest(c)
    q=replace(Quotas(),max_total_payload_bytes=512*1024**2)
    with tempfile.TemporaryDirectory(prefix="qos-r2-compare-")as tmp:
        db=Path(tmp)/"jobs.sqlite3";r=cls(db,quotas=q)
        count=instrument();t=time.perf_counter_ns();cpu=time.process_time_ns()
        # Three identical durable submissions; actual execute first two GHZ
        # and first compiler job. Remaining jobs demonstrate stored reuse
        # without falsely claiming execution.
        jobs=[r.submit("sam",c,backend=backend,**args)for _ in range(3)]
        submit_ns=time.perf_counter_ns()-t
        results=[]
        for j in jobs[:2 if name=="ghz"else 1]:
            s=r.run("sam",j);assert s["state"]=="SUCCEEDED",s
            rec=r.receipt("sam",j,compact=True)
            a=r.audit("sam",j,replay=True,expected_event_head=rec["event_head_sha256"]);assert a["passed"]
            results.append({"request_sha256":rec["request_sha256"],"batch_digest_root":rec["batch_digest_root"],
                            "batch_seeds":[b["seed"]for b in rec["batches"]],"measurement_sha256":[b["result"]["measurement_sha256"]for b in rec["batches"]],
                            "verified_batches":a["verified_batches"],"independent_batches":a["independently_verified_batches"]})
        # Identical status/read workload on every job, including queued jobs;
        # compact receipts still hash-check all input content.
        for j in jobs:
            for _ in range(2):r.status("sam",j);r.receipt("sam",j,compact=True)
        for j in jobs[len(results):]:r.cancel("sam",j)
        wall=time.perf_counter_ns()-t;cp=time.process_time_ns()-cpu
        with r.connect(snapshot=False)as d:d.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        try:
            import resource
            rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=="darwin"else 1024)
        except ImportError:rss=None
        with r.connect()as d:
            raw=d.execute("SELECT SUM(length(request)),SUM(result_bytes) FROM jobs").fetchone()
            logical=int(raw[0]+raw[1]);objects=0;object_bytes=0
            if which=="r2":
                st=r.storage_metrics("sam");logical=st["logical_payload_bytes"];objects=st["unique_circuits"];object_bytes=st["circuit_bytes"]
        result={"passed":True,"variant":which,"fixture":name,"source_circuit_sha256":source_hash,"qubits":c["qubits"],"gates":len(c["gates"]),
                "submitted_jobs":len(jobs),"executed_jobs":len(results),"cancelled_unexecuted":len(jobs)-len(results),"results":results,
                "wall_ns":wall,"process_cpu_ns":cp,"submit_wall_ns":submit_ns,"process_peak_rss_bytes":rss,"canonical_and_parse_work":count,
                "stored_job_request_bytes":int(raw[0]),"unique_circuit_objects":objects,"stored_circuit_bytes":object_bytes,
                "logical_payload_bytes":logical,"sqlite_file_bytes":db.stat().st_size,"r2_work":getattr(r,"work",None)}
        out.write_text(json.dumps(result,sort_keys=True,indent=2));print(which,name,result["wall_ns"],result["logical_payload_bytes"],flush=True)

def study(root,out):
    out.mkdir(parents=True,exist_ok=True)
    records={}
    # Predeclared reversed ordering balances ambient load across the two
    # workload families. Every worker is a fresh process with peak RSS.
    for name,order in [("ghz",("r1","r2")),("compiled-v2",("r2","r1"))]:
        for which in order:
            path=out/f"{name}-{which}.json"
            subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker",which,"--fixture",name,"--root",str(root),"--out",str(path)],check=True)
        a=json.load(open(out/f"{name}-r1.json"));b=json.load(open(out/f"{name}-r2.json"))
        assert a["results"]==b["results"] and a["source_circuit_sha256"]==b["source_circuit_sha256"]
        records[name]={"r1":a,"r2":b}
    result={"passed":True,"scope":"Matched actual 100k GHZ and compiler-v2 jobs, backend execution/verification unchanged; namespaced circuit dedupe and exact R1 canonical request/seed preserved. One cold process per variant/fixture; wall/CPU/RSS measured locally, no universal speed claim.","records":records}
    (out/"runtime-r2-study.json").write_text(json.dumps(result,sort_keys=True,indent=2));return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--worker",choices=["r1","r2"]);p.add_argument("--fixture",choices=["ghz","compiled-v2"]);p.add_argument("--root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if a.worker:worker(a.worker,a.fixture,a.root.resolve(),a.out.resolve())
    else:study(a.root.resolve(),a.out.resolve())
