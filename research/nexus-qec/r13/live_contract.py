"""Frozen interleaved shot manifest and strict raw-count replay; never submits jobs.
Provider identifiers are declared by the submitter, not cryptographic attestation.
"""
from receipts import load_joint,sha
from calibration import load_profile,device
from joint_search import BIN,read_binary,check_target,build_target,require
from datetime import datetime,timezone,timedelta
from pathlib import Path
import json,random,lzma
import numpy as np
import stim

def canonical(x):return json.dumps(x,separators=(",",":"),sort_keys=True,allow_nan=False).encode()
def parsedate(x):
    d=datetime.fromisoformat(x.replace("Z","+00:00"))
    if d.tzinfo is None:raise ValueError("timestamp needs timezone")
    return d.astimezone(timezone.utc)
def freeze(profile_path,now,live=False,blocks=16,shots=4096):
    d=load_profile(profile_path)
    require(d["backend"]=="ibm_sherbrooke","frozen physical layouts require Sherbrooke")
    now=parsedate(now)
    if live:
        date=parsedate(d["calibration_date"])
        require(timedelta(0)<=now-date<=timedelta(days=2),"fresh calibration required")
    require(type(blocks)is int and type(shots)is int and blocks>0 and shots>0,"budget")
    selected=load_joint();win=next(r["name"] for r in selected["comparisons"] if r["strict_admission"])
    arms=[]
    with device(d):
        for r in selected["final"]:
            if r["name"] not in ("incumbent-pair",win):continue
            f=BIN/r["binary"];s=BIN/r["source"];raw=f.read_bytes()
            require(sha(raw)==r["compressed_sha256"] and sha(lzma.decompress(raw))==r["qpy_sha256"] and sha(s.read_bytes())==r["source_sha256"],"binary digest")
            check_target(read_binary(f),build_target())
            arms.append({k:r[k] for k in ("name","basis","binary","source","qpy_sha256","source_sha256","compressed_sha256","chosen","decision_hex")})
    rng=random.Random(20270113);schedule=[]
    for block in range(blocks):
        order=list(range(len(arms)));rng.shuffle(order)
        for i in order:schedule.append(dict(index=len(schedule),block=block,arm=i,shots=shots))
    plan=dict(schema="nexus-qpu-r13-v1",backend=d["backend"],calibration_sha256=sha(Path(profile_path).read_bytes()),calibration_date=d["calibration_date"],frozen_at=now.isoformat(),live_target_checked=live,provider_execution="not_submitted",arms=arms,schedule=schedule)
    return plan

def replay(plan,results,allow_test=False):
    require(plan["live_target_checked"] or allow_test,"historical-only plan")
    require(results["plan_sha256"]==sha(canonical(plan)) and results["backend"]==plan["backend"],"plan binding")
    require(results["calibration_sha256"]==plan["calibration_sha256"],"calibration binding")
    require(len(results["runs"])==len(plan["schedule"]),"run census")
    seen=set();rows=[]
    for step,run in zip(plan["schedule"],results["runs"]):
        arm=plan["arms"][step["arm"]]
        require(run["index"]==step["index"] and run["qpy_sha256"]==arm["qpy_sha256"],"circuit binding")
        tag=run["job_id"];require(isinstance(tag,str) and tag and tag not in seen,"job identity");seen.add(tag)
        require(parsedate(run["completed_at"])>=parsedate(plan["frozen_at"]),"job timestamp")
        p=BIN/arm["source"];require(sha(p.read_bytes())==arm["source_sha256"],"source digest")
        src=stim.Circuit.from_file(str(p));counts=run["counts"]
        require(type(counts)is dict and bool(counts) and all(type(v)is int and v>0 and len(k)==src.num_measurements and set(k)<=set("01") for k,v in counts.items()),"counts format")
        require(sum(counts.values())==step["shots"],"shot budget")
        data=np.array([[ch=="1" for ch in reversed(k)] for k in counts],dtype=bool)
        det,obs=src.compile_m2d_converter().convert(measurements=data,separate_observables=True)
        chosen=arm["chosen"];dec=np.frombuffer(bytes.fromhex(arm["decision_hex"]),np.uint8)
        require(len(dec)==1<<len(chosen) and np.all(dec<=1),"decoder")
        ix=np.sum(det[:,chosen].astype(np.int64)<<np.arange(len(chosen)),axis=1)
        f=sum(int(v) for v,b in zip(counts.values(),dec[ix]!=obs[:,0]) if b)
        rows.append(dict(index=step["index"],arm=step["arm"],shots=step["shots"],failures=f))
    return dict(provider_attestation=False,scope="test receipt" if allow_test else "submitter-declared QPU raw counts, independently decoded; provider authenticity not attested",rows=rows)
