"""Campaign-bound non-substitutable live-memory alternative and exact MAG arithmetic audit."""
import argparse,hashlib,json,sys,subprocess
from fractions import Fraction as Q
from pathlib import Path
from graph_tight import upper_decimal

CAMPAIGN="8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756"
CAMPAIGN_SHA="35388f2cf5807cfa403414a768356d81acab895bcdc736b62ec1a3d3880ce27f"
PREVIOUS_SHA="8ba2dd341196322f06f0b46491ca155c1580e31c27631b0e862011e3a2151c71"
PINS={"graph_bound.py":"5d2f6fc1cbe42988a37cb4d89a01b311027f69563f84ec3318e99d5675bef8c6","graph_tight.py":"7e16d92860dc59cae2f5e82e25cf7da8891c13bf484ef96151aeb67bf8eb6079"}
MAG_COMMIT="5db5b2cf60a8163d654f2ae66f63d21e70e7e4fc"
MAG_PINS={"metrology/scalable_ledger.py":"eb6b823fd8921909b111853cc917a482e32236943705bd577b2ba05f8712457d","metrology/ledger_reconciliation.py":"d8eae0dbee1e68e21ae0c443d3033fb163dbe55844034157066be4027c91a443"}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def ledger(values,terms,unit):
    names=list(values)
    return {"unit":unit,"expected_quantities":names,"measurements":[{"id":k,"unit":unit,"nominal":str(v)} for k,v in values.items()],
      "balances":[{"id":k,"terms":{i:str(v) for i,v in t.items()}} for k,t in terms.items()],
      "expected_models":["exact"],"models":[{"id":"exact","rationale":"Exact arithmetic on conservative rational model bounds; no measurement calibration",
      "expected_uncertainties":["u_"+k for k in names],
      "nuisances":[{"id":"u_"+k,"lower":"0","upper":"0","kind":"independent","quantities":[k]} for k in names],
      "errors":{k:{"u_"+k:"1"} for k in names}}],"coverage_note":"Live-memory graphlike model only; never endpoint, hardware, or empirical rate"}
def main(root,out):
    root=Path(root);local=Path(__file__).parent
    camp=root/"qos-nexus-qec-r2/campaign.json";assert sha(camp)==CAMPAIGN_SHA
    x=json.loads(camp.read_text());assert x["problem_id"]==CAMPAIGN==digest(x["problem"])
    t=x["problem"]["inputs"]["target_joint_upper"];target=Q(t["numerator"],t["denominator"]);assert target==Q(1,100_000_000)
    import graph_bound,graph_tight
    for m in (graph_bound,graph_tight):assert sha(m.__file__)==PINS[Path(m.__file__).name]
    previous=root/"qos-nexus-qec/bound/unique-combined-receipt.json";assert sha(previous)==PREVIOUS_SHA
    p=json.loads(previous.read_text());prior=Q(next(r["joint_10000000"] for r in p["rows"] if r["basis"]=="z" and r["distance"]==13))
    rows=[]
    for f in ("final-low.json","final-high.json"):rows+=json.loads((local/f).read_text())["rows"]
    assert {(r["distance"],r["basis"]) for r in rows}=={(d,b) for d in (17,19,21,23) for b in "xz"} and len(rows)==8
    mag=root/"qos-nexus/repos/mag-grav";assert subprocess.check_output(["git","-C",str(mag),"rev-parse","HEAD"],text=True).strip()==MAG_COMMIT
    for path,h in MAG_PINS.items():assert sha(mag/path)==h
    sys.path.insert(0,str(mag.resolve()));from metrology.scalable_ledger import analyze,replay
    summary=[]
    for d in (17,19,21,23):
        rs={r["basis"]:r for r in rows if r["distance"]==d}
        for b,r in rs.items():
            assert r["shortest_logical_path"]==d and r["qubits_per_logical"]==2*d*d-1 and Q(r["finite_upper"])+Q(r["tail_upper"])==Q(r["upper"])
        exact=10_000_000*sum(Q(r["upper"]) for r in rs.values());assert exact==Q(rs["z"]["joint_10m"])
        bx,bz=[Q(upper_decimal(Q(rs[b]["upper"]))) for b in "xz"]
        ub=10_000_000*(bx+bz);assert ub>=exact
        admitted=ub<=target;assert admitted==rs["z"]["target_met"]
        q=ledger({"x_upper":bx,"z_upper":bz,"joint_probability":ub,"joint_percent_numeric":100*ub},
                    {"joint":{"x_upper":10_000_000,"z_upper":10_000_000,"joint_probability":-1},
                     "percent":{"joint_percent_numeric":Q(1,100),"joint_probability":-1}},"dimensionless")
        qc=analyze(q);assert qc["models"][0]["status"]=="consistent" and replay(q,qc)
        footprint=10_000_000*(2*d*d-1)
        p=ledger({"modeled_data_and_syndrome":footprint,"logical_width":10_000_000},{"encoding":{"logical_width":2*d*d-1,"modeled_data_and_syndrome":-1}},"qubit_count")
        pc=analyze(p);assert pc["models"][0]["status"]=="consistent" and replay(p,pc)
        summary.append({"distance":d,"per_logical":2*d*d-1,"modeled_data_and_syndrome_qubits":footprint,"exact_joint_bound":str(exact),"conservative_joint_upper":str(ub),"conservative_joint_percent":str(100*ub),"target_met":admitted,
                        "generic_MAG_probability_reconciliation":{"input":q,"certificate":qc},"generic_MAG_footprint_reconciliation":{"input":p,"certificate":pc}})
    best=min((r for r in summary if r["target_met"]),key=lambda r:r["modeled_data_and_syndrome_qubits"])
    shots=json.loads((local/"shot-replay.json").read_text());assert all(r["distance"]==19 and r["shots"]==10000 for r in shots["rows"])
    result={"passed":True,"campaign_id":CAMPAIGN,"campaign_sha256":CAMPAIGN_SHA,"contract_id":"surface_repeated_phenomenological_memory_v1",
      "scope":"Separate live repeated-memory alternative. Independent X/Z component data errors and readout p=1/1000; ideal gates/reset; d rounds; same R2/R3 cardinality-first randomized tie decoder. Not the campaign endpoint single terminal readout, not physical hardware or full gate-level fault tolerance.",
      "cross_contract_replacement":False,
      "target_joint_probability":str(target),"same_model_prior_d13_joint_upper":str(prior),"same_model_prior_footprint":3_370_000_000,
      "rows":summary,"best":best,"actual_memory_shots":shots,
      "runtime_source_sha256":{"high_precision_walk.py":sha(local/"high_precision_walk.py"),"test_precision.py":sha(local/"test_precision.py"),**PINS},
      "artifacts":{f:sha(local/f) for f in ("final-low.json","final-high.json","shot-replay.json","tests.log")},
      "MAG_generic_reconciliation":{"repository":"psalmprax/mag-grav","commit":MAG_COMMIT,"source_pins":MAG_PINS,"scope":"Verifies bound arithmetic and units, not theorem or hardware"}}
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(best["distance"],best["conservative_joint_upper"],best["modeled_data_and_syndrome_qubits"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);x=p.parse_args();main(x.root,x.out)
