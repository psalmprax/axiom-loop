"""Campaign-bound native timing evidence with explicit nanosecond units."""
from __future__ import annotations
import argparse,json,math
from fractions import Fraction as Q
from pathlib import Path
from adapter import *

def native_receipt(path,expected_sha,mag):
    path=Path(path);need(sha(path)==expected_sha,"native receipt fingerprint mismatch")
    r=json.loads(path.read_text());a,re=load_mag(mag)
    for name,h in r["sources"].items():
        need(name in ("native_replay.cpp","run_native.py") and sha(path.parent/name)==h,"native implementation pin mismatch")
    need(set(r["sources"])=={"native_replay.cpp","run_native.py"},"native source pins incomplete")
    need(r["campaign_id"]==CAMPAIGN and r["campaign_file_sha256"]==PINS["qos-nexus/campaign.json"] and r["r4_receipt_sha256"]==PINS["qos-r4/engine/results/10m-integrated.json"],"native campaign mismatch")
    need(r["passed"] and r["mismatches"]==0 and r["independent_negative_control"]["corruption_detected"] and integer(r["independent_negative_control"]["mismatched_dirty_bits"])>0,"native controls mismatch")
    N=integer(r["qubits"]);T=integer(r["tiles"]);lanes=integer(r["actual_basis_lanes_per_arm"]);n=integer(r["rounds_timed"]);w=integer(r["warmup_rounds"])
    need(N==10000000 and T==100 and "not a formal proof, physical QEC" in r["scope"],"native operating scope mismatch")
    need(integer(r["dirty_bit_comparisons_per_arm"])==N*lanes and integer(r["allocated_state_bytes"])==N*8*3,"native memory provenance mismatch")
    arms={x["tag"]:x for x in r["arms"]};need(len(arms)==len(r["arms"])>=4,"native duplicate arms")
    need(all(x["output_sha256"]==r["oracle_sha256"] for x in arms.values()),"native output disagreement")
    need(set(r["templates"])=={"primary","heldout"},"native template scope mismatch")
    costs={}
    for role in ("baseline","candidate"):
        costs[role]=(50*sum(integer(x[role]["gates"]) for x in r["templates"].values()),
                     50*sum(integer(x[role]["ccx"]) for x in r["templates"].values()))
        need(all((x["gates"],x["ccx"])==costs[role] for tag,x in arms.items() if tag.startswith(role+"-")),"native template cost sum mismatch")
    need(costs["baseline"]==(44379900,1146400),"R4 incumbent cost mismatch")
    expected=all(x<=y for x,y in zip(costs["candidate"],costs["baseline"])) and costs["candidate"]!=costs["baseline"]
    identical=all(x["candidate"]["sha256"]==x["baseline"]["sha256"] for x in r["templates"].values())
    need(r["candidate_cost_pareto"] is expected and r["candidate_same_as_r4"] is identical,"candidate promotion metric mismatch")
    ledgers=[];timings=[]
    for tag,x in arms.items():
        need(all(type(x[k]) is int and x[k]>=0 for k in ("gates","ccx","median_ns","min_ns","max_ns","threads")),"native integer evidence required")
        need(x["min_ns"]<=x["median_ns"]<=x["max_ns"],"invalid native timing range")
        g=x["gates"];cc=x["ccx"];need(g>=cc,"native cost invalid")
        ledgers.append(record(a,re,ledger("gate_count",{"total":g,"ccx":cc,"cx":g-cc},{"gate_partition":{"total":1,"ccx":-1,"cx":-1}}),"consistent"))
        raw=x.get("timings_ns");out={"tag":tag,"threads":x["threads"],"kernel_ns_reported":x["median_ns"],"samples":n,"raw_kernel_replay":False}
        if raw is not None:
            need(type(raw) is list and len(raw)==n and all(type(z) is int and z>0 for z in raw),"invalid raw kernel timings")
            so=sorted(raw);mid=Q(so[(n-1)//2]+so[n//2],2)
            need(so[0]==x["min_ns"] and so[-1]==x["max_ns"] and x["median_ns"] in (mid,so[n//2]),"reported timing statistic mismatch")
            vals={"reported":x["median_ns"],"selected":so[n//2] if x["median_ns"]!=mid else mid,
                  "lower_mid":so[(n-1)//2],"upper_mid":so[n//2],"midpoint":mid}
            out.update({"raw_kernel_replay":True,"conventional_midpoint_ns":string(mid),"statistic":"upper_order_statistic" if mid!=x["median_ns"] else "conventional_median",
                  "timing_ledger":record(a,re,ledger("ns",vals,{"reported":{"reported":1,"selected":-1},"midpoint":{"lower_mid":1,"upper_mid":1,"midpoint":-2}}),"consistent")})
        # Final native producer may provide separately named job ns samples.
        # Consume only explicit lists with "ns" in field; no inference from seconds/wall totals.
        for key in ("verified_job_timings_ns","job_timings_ns","end_to_end_timings_ns"):
            if key in x:
                rawjob=x[key];need(type(rawjob) is list and len(rawjob)==n and all(type(z) is int and z>0 for z in rawjob),"invalid raw job timings")
                so=sorted(rawjob);mid=Q(so[(n-1)//2]+so[n//2],2)
                reported=x.get("verified_job_median_ns")
                need(type(reported) is int and reported in (mid,so[n//2]),"reported job statistic mismatch")
                need(raw is not None and all(j>=k for k,j in zip(raw,rawjob,strict=True)),"verified-job time below kernel")
                vals={"reported":reported,"selected":so[n//2] if reported!=mid else mid,
                      "lower_mid":so[(n-1)//2],"upper_mid":so[n//2],"midpoint":mid}
                bal={"reported":{"reported":1,"selected":-1},"midpoint":{"lower_mid":1,"upper_mid":1,"midpoint":-2}}
                for i,(k,j) in enumerate(zip(raw,rawjob,strict=True)):
                    vals.update({f"kernel_{i}":k,f"job_{i}":j,f"nonkernel_{i}":j-k})
                    bal[f"job_partition_{i}"]={f"kernel_{i}":1,f"nonkernel_{i}":1,f"job_{i}":-1}
                out["verified_job_ns"]={"field":key,"conventional_midpoint":string(mid),"min":so[0],"max":so[-1],
                     "reported":reported,"statistic":"upper_order_statistic" if mid!=reported else "conventional_median",
                     "timing_ledger":record(a,re,ledger("ns",vals,bal,note="Actual verified-job wall ns includes kernel and recorded additional operations; shared setup/oracle generation separate."),"consistent")}
        timings.append(out)
    need(r["total_literal_gate_executions_all_arms"]==sum(x["gates"] for x in arms.values())*(n+w),"native execution count mismatch")
    gate_ctrl=record(a,re,ledger("gate_count",{"total":r["total_literal_gate_executions_all_arms"],"per_round":sum(x["gates"] for x in arms.values())},{"round_count":{"total":1,"per_round":-(n+w)}}),"consistent")
    return {"passed":True,"campaign_id":CAMPAIGN,"native_receipt_sha256":expected_sha,"native_receipt":path.name,
      "scope":"literal dirty-state host replay timing only: excludes quantum hardware and QEC, no universal speed claim",
      "candidate_cost_pareto":r["candidate_cost_pareto"],"candidate_same_as_r4":r["candidate_same_as_r4"],
      "candidate_costs":{k:{"gates":v[0],"toffoli_like":v[1]} for k,v in costs.items()},
      "dirty_bit_comparisons_per_arm":r["dirty_bit_comparisons_per_arm"],"allocated_state_bytes":r["allocated_state_bytes"],
      "timings":timings,"units":{"kernel":"ns","verified_job":"ns when raw samples declared","allocation":"bytes","gates":"count"},
      "gate_ledgers":ledgers+[gate_ctrl],"statistical_scope":"descriptive raw sample statistics only; no broad confidence interval"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--receipt",type=Path,required=True);p.add_argument("--sha",required=True);p.add_argument("--mag",type=Path,required=True);p.add_argument("--out",type=Path,required=True);x=p.parse_args()
    o=native_receipt(x.receipt,x.sha,x.mag);x.out.write_text(json.dumps(o,indent=2)+"\n")
    print(json.dumps({"passed":o["passed"],"candidate_same_as_r4":o["candidate_same_as_r4"],"timing_arms":len(o["timings"])}))
