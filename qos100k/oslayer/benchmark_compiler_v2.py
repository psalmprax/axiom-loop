"""Execute the later V2 candidate on exactly the OS primary dirty-state fixture."""
from pathlib import Path
import tempfile,argparse,json,gzip,time,random,gc
from .runtime import Runtime
from .ir import digest
from .benchmark_integration import _compact

def run(out,root):
    out.mkdir(parents=True,exist_ok=True)
    artifact=root/"compiler/output/primary-v2-optimized.json.gz"
    proof=json.loads((root/"compiler/output/primary-v2-receipt.json").read_text())
    original=json.load(gzip.open(artifact,"rb"));assert digest(original)==proof["v2_sha256"]
    assert original["qubits"]==100000 and not original["measure"] and len(original["gates"])==proof["v2_ops"]
    prior=json.loads((out/"os-integration-study.json").read_text())
    rng=random.Random(826174);prep=[["X",q]for q in range(100000)if rng.getrandbits(1)]
    assert digest(prep)==prior["rows"]["compiler_dirty_prep"]["sha256"]
    original["gates"]=prep+original["gates"];original["measure"]=list(range(100000))
    with tempfile.TemporaryDirectory(prefix="qos-compiler-v2-") as tmp:
        r=Runtime(Path(tmp)/"jobs.sqlite3");t=time.perf_counter_ns()
        j=r.submit("qos-benchmark",original,backend="basis-exact-v1",shots=2,seed=128,batch_size=2)
        del original;gc.collect();assert r.run("qos-benchmark",j)["state"]=="SUCCEEDED"
        a=_compact(r,"qos-benchmark",j,replay=True);elapsed=time.perf_counter_ns()-t
        expected=prior["rows"]["optimized"]["batch_results"][0]["measurement_sha256"]
        result=a["batch_results"][0]
        assert result["measurement_sha256"]==expected and result["metrics"]["static_toffoli_like"]==proof["v2_T"]
        report={"passed":True,"scope":"Persistent 100k-wire V2 compiler candidate, exact full-width dirty basis output and independent set-state replay. V1 and V2 rank-optimal scoped Toffoli counts equal; new V2 reduces CX, not T-like. No arbitrary coherent sampling inferred.",
                "source_artifact_sha256":proof["v2_sha256"],"v1_gates":proof["v1_ops"],"v2_gates":proof["v2_ops"],"v1_toffoli_like":proof["v1_T"],"v2_toffoli_like":proof["v2_T"],
                "matching_prior_measurement_sha256":expected,"elapsed_ns":elapsed,"job":a}
        (out/"os-compiler-v2-study.json").write_text(json.dumps(report,sort_keys=True,indent=2));return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1]);a=p.parse_args();run(a.out,a.root)
