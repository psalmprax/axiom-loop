"""Actual incumbent GHZ40 structured stream: network vs local with same checks."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import statistics
import math

def run(binary,mode,n,cp,fault="none"):
    args=[str(binary),mode,"--n",str(n),"--workers","4","--shards","4","--checkpoint",str(cp),"--fault-first",fault]
    t=time.perf_counter_ns()
    d=json.loads(subprocess.check_output(args,text=True,timeout=60))
    d["wall_ns_including_process"]=time.perf_counter_ns()-t
    assert d["logical_slots"]==n*40 and d["zero"]+d["one"]==n and d["verified_shards"]==4
    return d

def incumbent(binary,n):
    t=time.perf_counter_ns()
    d=json.loads(subprocess.check_output([str(binary),"coordinate",str(n),"4"],text=True,timeout=60))
    d["wall_ns_including_actual_incumbent_verification"]=time.perf_counter_ns()-t
    return d

def main(binary,old,out):
    binary=binary.resolve();old=old.resolve()
    assert (2*(1<<32)+math.isqrt(2*(1<<64)))//4==3665983897
    rows=[];faults=[]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for n in (250000,25000000):
            for i in range(3):
                x=run(binary,"ghz",n,d/f"network-{n}-{i}")
                y=run(binary,"ghz-local",n,d/f"local-{n}-{i}")
                z=incumbent(old,n)
                assert all(x[k]==y[k]==z[k] for k in ("zero","one","serial_fnv64","logical_slots"))
                assert x["fresh"]==y["fresh"]==4
                # Both supervisors run the same exact independent serial reference
                # and immutable per-range persistence; compare whole elapsed.
                resume=run(binary,"ghz",n,d/f"network-{n}-{i}")
                assert resume["fresh"]==0 and resume["reused"]==4
                assert resume["serial_fnv64"]==x["serial_fnv64"]
                rows.append(dict(network=x,local=y,incumbent=z,resume=resume))
        for mode in ("corrupt","disconnect"):
            p=d/mode;r=run(binary,"ghz",250000,p,mode)
            assert r["worker_refusals"]>=1 and r["fresh"]==4
            (p/"shard-0001.txt").unlink()
            rr=run(binary,"ghz",250000,p)
            assert rr["fresh"]==1 and rr["reused"]==3
            f=p/"shard-0000.txt";f.write_text("invalid\n")
            try:run(binary,"ghz",250000,p)
            except subprocess.CalledProcessError:
                assert f.read_text()=="invalid\n"
            else:raise AssertionError("corrupt GHZ checkpoint accepted")
            faults.append(dict(mode=mode,first=r,partial=rr,corrupted_checkpoint_rejected=True))
    out.write_text(json.dumps({"scope":"actual existing 40-wire GHZ independent preparations; structured stream only, not simultaneous coherent 10M/1B state; no guest network",
     "threshold":3665983897,"binary_sha256":hashlib.sha256(binary.read_bytes()).hexdigest(),
     "incumbent_binary_sha256":hashlib.sha256(old.read_bytes()).hexdigest(),"matched":rows,"faults":faults,
     "verification":"network and ghz-local identical independent serial reference, count/range/end and per-shard FNV replay + exact global serial FNV + checkpoint I/O; incumbent independently recomputes serial and shards on its existing path; warm restart skips worker jobs but revalidates all shots in independent reference"},indent=2)+"\n")
    for n in (250000,25000000):
        a=[r for r in rows if r["network"]["preparations"]==n]
        m=lambda key:statistics.median(r[key]["run_ns_including_spawn_network_checkpoint_replay"] for r in a)/1e6
        print(n, "counts",a[0]["network"]["zero"],a[0]["network"]["one"],"FNV",a[0]["network"]["serial_fnv64"],
              "network median ms",m("network"),"local median ms",m("local"),"resume median ms",m("resume"),
              "incumbent wall incl verification ms",statistics.median(r["incumbent"]["wall_ns_including_actual_incumbent_verification"] for r in a)/1e6)
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
