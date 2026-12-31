"""Actual persistent measurement-job execution on compiler and stabilizer assets."""
from __future__ import annotations
from dataclasses import replace
from pathlib import Path
import argparse,gzip,hashlib,json,random,tempfile,time,gc
from . import Runtime,Quotas
from .ir import digest,VERSION,MAX_GATES

def _compact(rt,ns,j,replay=False):
    st=rt.status(ns,j);rec=rt.receipt(ns,j,compact=True)
    assert st["state"]=="SUCCEEDED" and rec["complete_and_verified"],st
    audit=rt.audit(ns,j,replay=replay,expected_event_head=rec["event_head_sha256"])
    return {"status":st,"audit":audit,"event_head_sha256":rec["event_head_sha256"],
            "batch_digest_root":rec["batch_digest_root"],"batch_results":[b["result"]for b in rec["batches"]],
            "batch_verifications":[b["verification"]for b in rec["batches"]]}

def run(out,root):
    out.mkdir(parents=True,exist_ok=True)
    ns="qos-benchmark";rows={}
    # Large baseline explicit scientific quota, not default consumer quota.
    quota=replace(Quotas(),max_gates=MAX_GATES,max_backend_batch_memory=1024**3,max_total_backend_memory=2*1024**3)
    with tempfile.TemporaryDirectory(prefix="qos-benchmark-") as tmp:
        db=Path(tmp)/"jobs.sqlite3";rt=Runtime(db,quotas=quota)
        # 100,000-qubit coherent GHZ circuit; sparse terminal measurements.
        # Full-width GHZ verification is owned by stabilizer independent track.
        n=100000;ir={"version":VERSION,"qubits":n,"gates":[["H",0]]+[["CX",i,i+1]for i in range(n-1)],"measure":[0,1,n//2,n-1]}
        t=time.perf_counter_ns();j=rt.submit(ns,ir,backend="stabilizer-stim-v1",shots=32,seed=82737,batch_size=16)
        status=rt.run(ns,j,max_batches=1)
        assert status["state"]=="QUEUED" and status["completed_shots"]==16
        rt=Runtime(db,quotas=quota);assert rt.run(ns,j)["state"]=="SUCCEEDED"
        rows["stabilizer_resume"]=_compact(rt,ns,j,replay=True)
        rows["stabilizer_resume"]["elapsed_ns"]=time.perf_counter_ns()-t
        for b in rows["stabilizer_resume"]["batch_results"]:
            assert all(len(set(s))==1 for s in b["preview"]["first_shots"])
        print("stabilizer persistent GHZ pass",flush=True);del ir;gc.collect()
        compiler=root/"compiler/output";proof=json.loads((compiler/"primary-receipt.json").read_text())
        artifacts=proof["artifacts"] if "artifacts"in proof else proof["files"]
        # Exact same deterministic dirty state before each original circuit.
        rng=random.Random(826174);prep=[["X",q]for q in range(n)if rng.getrandbits(1)]
        rows["compiler_dirty_prep"]={"x_count":len(prep),"sha256":digest(prep),"scope":"one fixed full-width dirty computational basis input, two identical terminal readouts; external compiler certificate covers arbitrary inputs"}
        for label in ("source","strong","optimized"):
            p=compiler/f"primary-{label}.json.gz";raw=gzip.open(p,"rb").read();original=json.loads(raw)
            assert digest(original)==artifacts[label]["sha256_canonical"]
            assert original["qubits"]==n and not original["measure"]
            del raw
            g=original["gates"];original["gates"]=prep+g;del g;original["measure"]=list(range(n))
            t=time.perf_counter_ns();j=rt.submit(ns,original,backend="basis-exact-v1",shots=2,seed=128,batch_size=2)
            del original;gc.collect();s=rt.run(ns,j);assert s["state"]=="SUCCEEDED",s
            rows[label]=_compact(rt,ns,j,replay=False)
            rows[label]["elapsed_ns"]=time.perf_counter_ns()-t
            rows[label]["source_artifact_sha256"]=artifacts[label]["sha256_canonical"]
            print("compiler",label,"persistent exact signed basis pass",rows[label]["elapsed_ns"],flush=True);gc.collect()
        digests={rows[x]["batch_results"][0]["measurement_sha256"]for x in ("source","strong","optimized")}
        assert len(digests)==1
        counts={x:rows[x]["batch_results"][0]["metrics"]["static_toffoli_like"]for x in ("source","strong","optimized")}
        assert counts=={"source":1268458,"strong":42184,"optimized":10786}
        result={"passed":True,"scope":"100k-width persistent measurement jobs; connected ideal GHZ and full-width computational-basis compiler replay; distinct from physical hardware/competition decoder or QEC","quota":quota.__dict__,
                "stabilizer_durable_batches":2,"all_compiler_output_digests_equal":True,"compiler_toffoli_like":counts,"rows":rows}
        (out/"os-integration-study.json").write_text(json.dumps(result,sort_keys=True,indent=2))
        return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1]);a=p.parse_args()
    run(a.out,a.root)
