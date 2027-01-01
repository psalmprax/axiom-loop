"""Predeclared paired QPU experiment. Preparation and analysis ONLY; no job submission."""
import argparse,hashlib,json
from pathlib import Path
from topology import HERE,ROOT,BIN
from hardware import native,decoder
from snapshot import audit_counts
from campaign import read_binary

def plan(shots=2048):
    if type(shots) is not int or not 1<=shots<=100000:raise ValueError("shot count")
    rows=[]
    for a in (-1,0,1):
        for b in "xz":
            p=ROOT/"r9/binaries"/f"sherbrooke-{b}3.qpy" if a==-1 else BIN/f"rotated-{b}3-p{a}.qpy"
            rows.append(dict(architecture=a,basis=b,shots=shots,path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    return dict(status="not submitted",shots_per_circuit=shots,total_shots=6*shots,
                requirements=["accessible calibrated ECR backend with exact historical physical indices or re-route and re-certify",
                              "current target and calibration timestamp", "reset and mid-circuit measurement supported",
                              "provider job ID and unmodified raw counts", "interleave and repeat baseline and candidate at same calibration"],
                decoder="frozen R9 reference",rows=rows)

def analyze(counts,shots,b):
    if b not in "xz" or len(b)!=1 or type(shots) is not int or shots<=0:raise ValueError("basis or shots")
    if not isinstance(counts,dict) or not counts or any(type(v)is not int or v<=0 for v in counts.values()) or sum(counts.values())!=shots:raise ValueError("raw count census")
    src=native(b,3)
    return dict(scope="Analysis of supplied raw counts; provenance not authenticated by this command",**audit_counts(src,counts,decoder(src)))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path);p.add_argument("--shots",type=int,default=2048);p.add_argument("--counts",type=Path);p.add_argument("--basis",choices=["x","z"])
    a=p.parse_args();result=analyze(json.loads(a.counts.read_text()),a.shots,a.basis) if a.counts else plan(a.shots)
    data=json.dumps(result,indent=2)+"\n"
    if a.out:a.out.write_text(data)
    else:print(data)
