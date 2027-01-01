"""Resumable disjoint prefix traversal; no simulated-agent-count inflation."""
import concurrent.futures as cf
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

def tasks():
    for r in range(3, 7):
        for k in range(2, r+1):
            t=(1<<r)|(1<<k)-1
            forbidden={t,*(t^(1<<j) for j in range(r+1))}
            for first in range(1<<(r+1)):
                if first in forbidden: continue
                if any(j!=k-1 and not (first>>j&1) and first>>(j+1)&1 for j in range(r-1)): continue
                yield r,k,first

def run(root, binary, task, digest):
    r,k,f=task
    out=root/f"{r}-{k}-{f}.json"
    if out.exists():
        d=json.loads(out.read_text())
        if d["complete"] and d["source_sha256"]==digest and (d["r"],d["k"],d["first"])==task:
            return d
    d=json.loads(subprocess.check_output([str(binary),str(r),str(k),str(f)]))
    assert d["complete"] and d["legal"] and (d["r"],d["k"],d["first"])==task
    d["source_sha256"]=digest
    tmp=out.with_suffix(".tmp"); tmp.write_text(json.dumps(d,separators=(",",":"))); tmp.replace(out)
    return d

def summary(root):
    ts=list(tasks()); done={}
    for t in ts:
        p=root/("%d-%d-%d.json"%t)
        if p.exists():
            d=json.loads(p.read_text())
            if d["complete"]: done[t]=d
    total=0; intervals=[]; strata=[]; candidates={}
    for r in range(3,7):
        block=1<<(r*(r+1))
        for k in range(r+1):
            keys=[t for t in ts if t[:2]==(r,k)]
            complete=k<=1 or all(t in done for t in keys)
            ds=[done[t] for t in keys if t in done]
            strata.append(dict(n=2*r+1,k=k,completed=len(ds),tasks=len(keys),closed=complete,valid=sum(d["valid"] for d in ds),leaves=sum(d["leaves"] for d in ds)))
            if complete:
                intervals.extend((total+b*block,total+(b+1)*block) for b in range(1<<r) if b.bit_count()==k)
            for d in ds:
                for c in d["candidates"]:
                    key=(c["n"],c["rank"])
                    candidates[key]=c
        total+=(1<<r)*block
    merged=[]
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(merged[-1][1],b))
        else: merged.append((a,b))
    # R11's original partition gives the first r owners q+1 ranks each.
    m=10**13
    q,r=divmod(total,m)
    cut=(q+1)*r
    closed=0
    for a,b in merged:
        for lo,hi,base,width in ((0,cut,0,q+1),(cut,total,r,q)):
            x,y=max(a,lo),min(b,hi)
            if x<y: closed+=max(0,(y-lo)//width-((x-lo+width-1)//width))
    result=dict(tasks=len(ts),completed=len(done),rank_universe=total,covered_rank_span=sum(b-a for a,b in merged),fully_orbit_covered_virtual_assignments=closed,virtual_assignments=m,strata=strata,representative_leaves=sum(d["leaves"] for d in done.values()),valid_representatives=sum(d["valid"] for d in done.values()),nodes=sum(d["nodes"] for d in done.values()),cpu_seconds=sum(d["seconds"] for d in done.values()),candidates=sorted(candidates.values(),key=lambda c:(c["n"],-min(c["dx"],c["dz"]),c["edges"],c["degree"],c["rank"])))
    p=root/"summary.tmp";p.write_text(json.dumps(result,separators=(",",":")));p.replace(root/"summary.json")
    return result

if __name__=="__main__":
    root=Path(sys.argv[1]).resolve(); root.mkdir(parents=True,exist_ok=True)
    binary=Path(sys.argv[2]).resolve()
    digest=hashlib.sha256(Path(__file__).with_name("css_orbits.cpp").read_bytes()).hexdigest()
    with cf.ThreadPoolExecutor(max_workers=int(sys.argv[3])) as pool:
        futures=[pool.submit(run,root,binary,t,digest) for t in tasks()]
        for f in cf.as_completed(futures):
            d=f.result()
            s=summary(root)
            if s["completed"]%10==0 or s["completed"]==s["tasks"]:
                print(s["completed"],s["tasks"],s["representative_leaves"],s["fully_orbit_covered_virtual_assignments"], flush=True)
