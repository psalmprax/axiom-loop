"""Recompute summarized R14 evidence from content-addressed epoch receipts.

Does not attest upstream sampling or physical hardware. Independently calculates
sign-test tails by integer binomial coefficients instead of SciPy.
"""
from pathlib import Path
from math import comb
from fractions import Fraction
import hashlib,json,lzma
ROOT=Path(__file__).resolve().parent
def require(x,msg):
    if not x:raise ValueError(msg)
def sha(v):return hashlib.sha256(v).hexdigest()
def episodes(panel):
    rows=[]
    for item in panel["episodes"]:
        file=ROOT/"evidence"/item["file"]
        raw=file.read_bytes();require(sha(raw)==item["sha256"],"episode digest")
        r=json.loads(raw);rows.extend(r if isinstance(r,list) else [r])
    require(sorted(r["episode"] for r in rows)==list(range(len(rows))),"episode census")
    require(len({x["seed"] for r in rows for x in r["epochs"]})==sum(len(r["epochs"]) for r in rows),"seed reuse")
    return rows
def probability(gains):
    w=sum(v>0 for v in gains);l=sum(v<0 for v in gains);n=w+l
    return w,l,Fraction(sum(comb(n,k) for k in range(w,n+1)),1<<n) if n else Fraction(1)
def check():
    out={}
    for name in ("adaptive","portfolio","robust","robust-confirm"):
        p=ROOT/"evidence"/f"{name}.json"
        data=json.loads(p.read_bytes());count=0;good=[]
        if name=="robust-confirm":
            require(sha((ROOT/"evidence/robust.json").read_bytes())==data["frozen_receipt_sha256"],"frozen receipt")
        for r in data.get("layouts",[]):
            f=ROOT/"binaries"/r["binary"];v=f.read_bytes();require(sha(v)==r["compressed_sha256"] and sha(lzma.decompress(v))==r["qpy_sha256"] and sha((ROOT/"binaries"/r["source"]).read_bytes())==r["source_sha256"],"binary digest")
        for panel in data["panels"]:
            rows=episodes(panel);count+=len(rows)
            epoch_count=sum(len(r["epochs"]) for r in rows)
            # Fixed 4096 evaluation shots per epoch.
            if name=="adaptive":
                require(panel["shots"]==epoch_count*4096 and panel["pilot_shots"]==epoch_count*256,"shot census")
                sums={k:sum(r["failures"][k] for e in rows for r in e["epochs"]) for k in data["policies"]}
                require(sums==panel["totals"],"aggregate failures")
                gains=[sum(r["failures"]["static_mix"]-r["failures"]["pilot_soft"] for r in e["epochs"]) for e in rows]
                w,l,pv=probability(gains);require(gains==panel["episode_gains"] and (w,l)==(panel["wins"],panel["losses"]) and abs(float(pv)-panel["p"])<1e-14,"sign test")
                good.append(pv<=Fraction(1,80) and sum(gains)>0)
            else:
                require(panel["shots_per_basis"]==epoch_count*4096 and panel["pilot_shots"]==epoch_count*(4*256 if name=="portfolio" else 4*1024),"shot census")
                summary=panel["baselines"] if name=="portfolio" else panel["counts"]
                ref,cand=("fixed_reference","adaptive") if name=="portfolio" else ("fixed","robust")
                for k,values in summary.items():
                    require([sum(r[k][b] for e in rows for r in e["epochs"]) for b in range(2)]==values,"aggregate failures")
                for b,r in enumerate(panel["comparisons"]):
                    gains=[sum(v[ref][b]-v[cand][b] for v in e["epochs"]) for e in rows];w,l,pv=probability(gains)
                    require(gains==r["gains"] and (w,l)==(r["wins"],r["losses"]) and abs(float(pv)-r["p"])<1e-14,"sign test")
                    good.append(pv<=Fraction(1,80) and sum(gains)>0)
        require(data["strict_admission"]==all(good),"strict admission")
        out[name]=dict(episodes=count,strict_admission=all(good),receipt_sha256=sha(p.read_bytes()))
    return out
if __name__=="__main__":print(json.dumps(check(),indent=2))
