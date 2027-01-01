"""Independent MAG exact unit/budget reconciliation for the new QEC certificate."""
import argparse,hashlib,json,math,sys,subprocess
from fractions import Fraction as Q
from pathlib import Path
from graph_tight import upper_decimal
CAMPAIGN="6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116"
MAG_PINS={"metrology/scalable_ledger.py":"eb6b823fd8921909b111853cc917a482e32236943705bd577b2ba05f8712457d",
"metrology/ledger_reconciliation.py":"d8eae0dbee1e68e21ae0c443d3033fb163dbe55844034157066be4027c91a443"}
MAG_COMMIT="5db5b2cf60a8163d654f2ae66f63d21e70e7e4fc"

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def ledger(values,terms,unit):
    names=list(values)
    return {"unit":unit,"expected_quantities":names,"measurements":[{"id":k,"unit":unit,"nominal":str(v)} for k,v in values.items()],
      "balances":[{"id":k,"terms":{i:str(v) for i,v in t.items()}} for k,t in terms.items()],
      "expected_models":["exact"],"models":[{"id":"exact","rationale":"Exact arithmetic on outward-rounded scoped bound and baseline, no measurement calibration",
      "expected_uncertainties":["u_"+k for k in names],
      "nuisances":[{"id":"u_"+k,"lower":"0","upper":"0","kind":"independent","quantities":[k]} for k in names],
      "errors":{k:{"u_"+k:"1"} for k in names}}],"coverage_note":"Modeled memory proof arithmetic only, separate from hardware or empirical error"}

def run(campaign,receipt,mag):
    cam=json.loads(Path(campaign).read_text());r=json.loads(Path(receipt).read_text())
    assert cam["problem_id"]==CAMPAIGN==digest(cam["problem"])==r["campaign_id"] and r["campaign_sha256"]==sha(campaign)
    assert subprocess.check_output(["git","-C",str(mag),"rev-parse","HEAD"],text=True).strip()==MAG_COMMIT
    for p,h in MAG_PINS.items():assert sha(Path(mag)/p)==h
    sys.path.insert(0,str(Path(mag).resolve()))
    from metrology.scalable_ledger import analyze,replay
    results=[]
    for N,d in ((100000,11),(10000000,13)):
        base=cam["problem"]["inputs"]["baseline"][str(N)]
        prior=Q(base["joint_memory_upper"]["numerator"],base["joint_memory_upper"]["denominator"])
        rows={x["basis"]:x for x in r["rows"] if x["distance"]==d}
        x,z=[Q(upper_decimal(Q(rows[b]["upper"]))) for b in "xz"]
        candidate=N*(x+z);exact=Q(rows["z"][f"joint_{N}"])
        assert candidate>=exact and candidate-exact<=Q(2*N,10**30)
        assert candidate<prior<Q(1,2000)
        vals={"baseline_probability":prior,"candidate_probability":candidate,"basis_x":x,"basis_z":z,
              "budget_probability":Q(1,2000),"improvement":prior-candidate,"headroom":Q(1,2000)-candidate,
              "candidate_percent_numeric":100*candidate}
        bal={"joint":{"basis_x":N,"basis_z":N,"candidate_probability":-1},
             "baseline":{"baseline_probability":1,"candidate_probability":-1,"improvement":-1},
             "headroom":{"budget_probability":1,"candidate_probability":-1,"headroom":-1},
             "percent_to_probability":{"candidate_percent_numeric":Q(1,100),"candidate_probability":-1}}
        pos=ledger(vals,bal,"dimensionless");cert=analyze(pos);assert cert["models"][0]["status"]=="consistent" and replay(pos,cert)
        evil=dict(vals);evil["candidate_probability"]=vals["candidate_percent_numeric"]
        neg=ledger(evil,bal,"dimensionless");bad=analyze(neg);assert bad["models"][0]["status"]=="inconsistent" and replay(neg,bad)
        phys=base["modeled_data_and_syndrome_qubits"];assert phys==N*(2*d*d-1)
        p=ledger({"logical_width":N,"modeled_physical_footprint":phys},{"model_width":{"logical_width":2*d*d-1,"modeled_physical_footprint":-1}},"qubit_count")
        pc=analyze(p);assert pc["models"][0]["status"]=="consistent" and replay(p,pc)
        results.append({"width":N,"distance":d,"baseline_probability":str(prior),"candidate_outward_probability":str(candidate),"exact_candidate_probability":str(exact),
                        "relative_bound_reduction":str((prior-candidate)/prior),"physical_footprint":phys,
                        "positive":{"input":pos,"certificate":cert},"unit_negative":{"input":neg,"certificate":bad},"footprint":{"input":p,"certificate":pc}})
    return {"passed":True,"campaign_id":CAMPAIGN,"scope":"Independent generic MAG exact model ledger, not proof search nor physical calibration",
            "source_receipt_sha256":sha(receipt),"source_campaign_sha256":sha(campaign),"mag_commit":MAG_COMMIT,"mag_pins":MAG_PINS,"results":results}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--campaign",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True);p.add_argument("--mag",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=run(a.campaign,a.receipt,a.mag);a.out.write_text(json.dumps(o,indent=2)+"\n")
    print([x["relative_bound_reduction"] for x in o["results"]])
