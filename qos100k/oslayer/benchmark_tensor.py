"""Persistent exact-MPS jobs, full terminal measurement and dense interference control."""
from pathlib import Path
import tempfile,argparse,json,time
from .runtime import Runtime
from .ir import VERSION
from .benchmark_integration import _compact

def run(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qos-tensor-") as tmp:
        db=Path(tmp)/"jobs.sqlite3";r=Runtime(db);ns="tensor-benchmark";n=100000
        # Exact source benchmark's connected path, full width.
        g=[["H",q]for q in range(n)]+[["T",q]for q in range(2,n,3)]+[["CCX",q,q+1,q+2]for q in range(0,n-2,3)]+[["CZ",q,q+1]for q in range(n-1)]
        assert len(g)==266665
        ir={"version":VERSION,"qubits":n,"gates":g,"measure":list(range(n))}
        t=time.perf_counter_ns();j=r.submit(ns,ir,backend="exact-mps",shots=1,seed=20261231154230,batch_size=1)
        s=r.run(ns,j);assert s["state"]=="SUCCEEDED",s
        a=_compact(r,ns,j,replay=True);a["elapsed_ns"]=time.perf_counter_ns()-t
        assert a["batch_verifications"][0]["independent"]
        small={"version":VERSION,"qubits":3,"gates":[["H",0],["H",1],["H",2],["T",2],["CCX",0,1,2],["CZ",1,2],["H",2]],"measure":[0,1,2]}
        j=r.submit(ns,small,backend="exact-mps",shots=12,seed=7211,batch_size=6);assert r.run(ns,j)["state"]=="SUCCEEDED"
        b=_compact(r,ns,j,replay=True);assert all(x["independent"]for x in b["batch_verifications"])
        result={"passed":True,"scope":"Persistent 100k connected exact bounded-bond MPS terminal Z measurement independently verified for uniform-amplitude family; small nonuniform interference dense verification. No arbitrary nonlinear 100k or hardware claim.",
                "large":a,"small_interference":b}
        (out/"os-tensor-study.json").write_text(json.dumps(result,sort_keys=True,indent=2))
        return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();run(a.out)
