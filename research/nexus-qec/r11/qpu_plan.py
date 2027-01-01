"""No-submission live hardware experiment plan and strict raw count analysis."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
from async_trial import HERE,BIN
from hardware import native,decoder,upper95

def plan(shots=4096):
    if type(shots)is not int or not 1<=shots<=100000:raise ValueError("shots")
    rows=[]
    for a,p in ((-1,"original"),(1,"all")):
        for b in "xz":
            f=BIN/f"async-a{a}-{p}-{b}.qpy"
            rows.append(dict(architecture=a,policy=p,basis=b,shots=shots,binary=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    return dict(status="not submitted",total_shots=4*shots,circuits=rows,
                requirements=["live accessible backend and current target edge/direction support; no stale physical mapping assumed",
                              "same calibration and interleaved randomized arm order recorded","mid-circuit measurement and reset support",
                              "actual scheduled pulse/idle/crosstalk constraints must be checked; removal of barriers is not a hardware timing guarantee",
                              "raw counts, provider job identifier, backend name, timestamp and target identity",
                              "separate future calibration and holdout batches; no credentials in repository"],
                acceptance="Fixed equal-method marginal decoder and all stratum error/resource checks; no physical record claim without authenticated provider data")

def analyze(a,b,counts,shots,certificate):
    if type(a)is not int or a not in (-1,1)or b not in ("x","z")or type(shots)is not int or shots<=0:raise ValueError("arm")
    if not isinstance(counts,dict)or not counts or any(type(w)is not int or w<=0 for w in counts.values())or sum(counts.values())!=shots:raise ValueError("shot census")
    src=native(b,3);strings=list(counts)
    if any(type(s)is not str or len(s)!=src.num_measurements or set(s)-{"0","1"}for s in strings):raise ValueError("raw count format")
    raw=np.array([[ch=="1"for ch in reversed(s)]for s in strings],dtype=bool)
    d,y=src.compile_m2d_converter().convert(measurements=raw,separate_observables=True)
    row=next(r for r in certificate["rows"]if r["architecture"]==a and r["basis"]==b)
    dec=np.frombuffer(bytes.fromhex(row["decision_hex"]),np.uint8)
    if hashlib.sha256(dec.tobytes()).hexdigest()!=row["decision_sha256"]:raise ValueError("decision digest")
    idx=np.sum(d[:,row["chosen"]].astype(np.int64)<<np.arange(len(row["chosen"])),axis=1)
    weights=np.asarray([counts[k]for k in strings],dtype=np.int64)
    fail=int(weights[dec[idx]!=y[:,0]].sum())
    return dict(scope="analysis of supplied raw counts; provider provenance not authenticated",shots=shots,failures=fail,upper95=upper95(fail,shots))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path);p.add_argument("--shots",type=int,default=4096);p.add_argument("--counts",type=Path);p.add_argument("--architecture",type=int);p.add_argument("--basis",choices=["x","z"]);p.add_argument("--certificate",type=Path);a=p.parse_args()
    x=analyze(a.architecture,a.basis,json.loads(a.counts.read_text()),a.shots,json.loads(a.certificate.read_text()))if a.counts else plan(a.shots)
    data=json.dumps(x,indent=2)+"\n"
    if a.out:a.out.write_text(data)
    else:print(data)
