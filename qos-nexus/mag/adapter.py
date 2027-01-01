"""Campaign-bound generic metrology: exact evidence reconciliation, never physical calibration."""
from __future__ import annotations
from collections import Counter
import copy,hashlib,json,math,subprocess,sys
from fractions import Fraction as Q
from pathlib import Path

MAG_COMMIT="5db5b2cf60a8163d654f2ae66f63d21e70e7e4fc"
CAMPAIGN="dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8"
MAG_PINS={"metrology/scalable_ledger.py":"eb6b823fd8921909b111853cc917a482e32236943705bd577b2ba05f8712457d",
 "metrology/ledger_reconciliation.py":"d8eae0dbee1e68e21ae0c443d3033fb163dbe55844034157066be4027c91a443"}
QEC_PROOF="qos-r3/qec/w10m.json.proofs/0994c1e6754be2fcb7b20e84bd940279f463ae338e97c1abdb6a9d4cace9b199.json"
PINS={
 "qos-nexus/campaign.json":"d7a2252dfe60a6ed59d6699b4289258d3a10e9c054b00c49cdb8d41b438605e0",
 "qos-r3/qec/receipt.json":"fe0ff6f362598096bea14152b5df03e1201a746de544caef4224c9b83f91d4c9",
 "qos-r3/qec/w10m.json":"94691a3f70860a8711e63c4ce4017cfd1db8a2fab60ae86b383640a0386cc468",
 QEC_PROOF:"5fa2a9fde8ee5db98ddde2821918a844d80da509c0bcb423fb268faad88fb93e",
 "qos-r2/qec/tiebound_receipt.json":"e79019e181272a5d3bb8ae60253e9b94f13f9898aea5b5c559e627777683dc60",
 "qos-r2/qec/tie_replay_receipt.json":"a07bf792bd177130e180e956b4b276fcb0ed9b378101f62e48137b8d56302d0e",
 "qos-r4/engine/results/10m-integrated.json":"3c4d64c6a1a72a2e3066d5457feb147afc348e79521a583039485a4709fbaba5",
 "qos-r3/program/results/stable10m/program.json":"206f5beb7075127d713e4695b5c0d2283719675c6610f08bccc096d056d31e57",
 "qos-r4/audit/offset-independent.json":"dd06097b8cb4f4331c1c0a8bdaa1beda8d4355c3827f7f3128073f1955960f97",
 "qos-r4/proof/output/primary-benchmark.json":"7a75eb6045b031fdaed86e82c5b137f7a258037935a4fb5a7c5ac58c43a3ce4a",
 "qos-r4/proof/output/heldout-benchmark.json":"15b8871dd535130e5685159f90dcdf9ebb8528a10c5fa47a0e434d8100835eb1",
 "qos-r3/program/results/native10m.json":"a609ad8c49f098291daf028f065d85d8fe5dcee47a5e60a5c1223c83c8a20734"}
NOISE={"data_x":"1/1000","data_z":"1/1000","gate":"0","independent_faults":True,"readout":"1/1000","reset":"0"}

def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def integer(x):
    need(type(x) is int and x>=0,"nonnegative exact integer required");return x
def exact(x):
    need(type(x) in (str,int),"no float coercion");return Q(x)
def string(x):return str(Q(x))

def load_mag(repo):
    repo=Path(repo).resolve()
    need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()==MAG_COMMIT,"MAG revision mismatch")
    for p,h in MAG_PINS.items():need(sha(repo/p)==h,"MAG implementation hash mismatch")
    for n,p in [("metrology.scalable_ledger","metrology/scalable_ledger.py"),("metrology.ledger_reconciliation","metrology/ledger_reconciliation.py")]:
        if n in sys.modules:need(Path(sys.modules[n].__file__).resolve()==repo/p,"foreign metrology module loaded")
    sys.path.insert(0,str(repo))
    try:from metrology.scalable_ledger import analyze,replay
    finally:sys.path.pop(0)
    return analyze,replay

def load_sources(root):
    root=Path(root);r={}
    for path,h in PINS.items():
        p=root/path;need(sha(p)==h,"source receipt pin mismatch: "+path);r[path]=json.loads(p.read_text())
    campaign=r["qos-nexus/campaign.json"]
    need(campaign["problem_id"]==CAMPAIGN==digest(campaign["problem"]),"campaign mismatch")
    need(campaign["problem"]["inputs"]["stage_pins"]["mag-grav"]==MAG_COMMIT,"campaign MAG pin mismatch")
    return r

def ledger(unit,values,balances,bounds=None,note="exact receipt arithmetic; not a new experiment"):
    bounds=bounds or {}
    ids=list(values)
    errors={i:{"u_"+i:"1"} for i in ids}
    return {"unit":unit,"expected_quantities":ids,
       "measurements":[{"id":i,"unit":unit,"nominal":string(v)} for i,v in values.items()],
       "balances":[{"id":i,"terms":{k:string(v) for k,v in x.items()}} for i,x in balances.items()],
       "expected_models":["declared"],"models":[{"id":"declared","rationale":note,
            "expected_uncertainties":["u_"+i for i in ids],
            "nuisances":[{"id":"u_"+i,"kind":"independent","quantities":[i],"lower":string(bounds.get(i,(0,0))[0]),"upper":string(bounds.get(i,(0,0))[1])} for i in ids],
            "errors":errors}],"coverage_note":note}
def record(analyze,replay,r,expect,manual_farkas=None):
    out=analyze(r);proposal_status=out["models"][0]["status"]
    if proposal_status=="abstain" and manual_farkas is not None:
        # Exact positive residual witness from named inequality rows; MAG's
        # independent checker, not LP status, determines acceptance.
        out["models"][0].update(status="inconsistent",certificate=manual_farkas)
        out["status"]="all_declared_models_inconsistent"
    need(replay(r,out),"independent MAG rational replay failed")
    need(out["models"][0]["status"]==expect,"unexpected exact ledger decision")
    return {"input":r,"certificate":out,"expected_model_status":expect,"initial_solver_status":proposal_status,"independent_replayed":True}

def qec_claim(scope,kind):
    need(scope=="modeled_phenomenological_memory" and kind=="analytic_upper_bound","hardware error or direct empirical whole-memory claim refused")

def qec(r,analyze,replay):
    qec_claim("modeled_phenomenological_memory","analytic_upper_bound")
    c=r["qos-nexus/campaign.json"]["problem"]["inputs"]
    w=c["workloads"]["qec"]
    proof=r[QEC_PROOF];state=r["qos-r3/qec/w10m.json"];receipt=r["qos-r3/qec/receipt.json"]
    inc=receipt["runs"]["w10m_resume"]["incumbent"]
    need(receipt["native_shot_runs"]==0 and state["state_sha256"]==digest(state["state"]) and state["state"]["incumbent"]==inc,"checkpoint provenance mismatch")
    need(inc["id"]==proof["id"] and inc["artifact_sha256"]==PINS[QEC_PROOF] and inc["args"]["contract_sha256"]==digest(proof["contract"]),"fresh proof provenance mismatch")
    contract=proof["contract"];need(contract["noise"]==NOISE and type(contract["noise"]["independent_faults"]) is bool and contract["metric"]=="union_of_separate_X_Z_memory_bounds","noise scope changed")
    N=integer(contract["logical_width"]);d=integer(proof["distance"])
    need(N==10000000==c["qubits"] and d==w["distance"] and exact(contract["joint_failure_budget"])==Q(w["union_target"]["numerator"],w["union_target"]["denominator"]),"QEC campaign scope mismatch")
    need(set(proof["proofs"])=={"x","z"} and all(proof["proofs"][b]["exact_sha256"]==inc["proof_hashes"][b] for b in ("x","z")),"missing basis proof")
    x,z=[exact(proof["proofs"][b]["per_logical_upper"]) for b in ("x","z")]
    joint=exact(inc["joint_upper"]);budget=exact(contract["joint_failure_budget"]);head=budget-joint
    need(head>0 and inc["passed"],"modeled bound fails")
    old=r["qos-r2/qec/tiebound_receipt.json"];oldrow=next(a for a in old["rows"] if a["basis"]=="z" and a["distance"]==d)
    oldbound=exact(oldrow["joint_both_10000000_upper"]);need(oldbound>joint,"R3 must tighten the arithmetic upper only")
    # Explicitly normalize percent value through coefficient 1/100, while
    # keeping a dimensionless record. No mixed ns, counts, probability.
    vals={"x_per_logical_bound":x,"z_per_logical_bound":z,"joint_probability":joint,
         "joint_percent_numeric":100*joint,"budget_probability":budget,"headroom_probability":head,
         "prior_R2_bound":oldbound,"bound_improvement":oldbound-joint}
    bal={"sum_bases":{"x_per_logical_bound":N,"z_per_logical_bound":N,"joint_probability":-1},
         "percent_to_probability":{"joint_percent_numeric":Q(1,100),"joint_probability":-1},
         "error_budget":{"budget_probability":1,"joint_probability":-1,"headroom_probability":-1},
         "prior_comparison":{"prior_R2_bound":1,"joint_probability":-1,"bound_improvement":-1}}
    pos=record(analyze,replay,ledger("dimensionless",vals,bal,note="Model proof upper only, normalized percent; no hardware calibration."),"consistent")
    wrong=dict(vals);wrong["joint_probability"]=wrong["joint_percent_numeric"]
    neg=record(analyze,replay,ledger("dimensionless",wrong,bal,note="Controlled percent-as-probability conversion fault."),"inconsistent")
    nphys=integer(inc["modeled_physical_qubits"]);need(nphys==w["modeled_physical_qubits"],"physical model footprint changed")
    counts=record(analyze,replay,ledger("qubit_count",{"virtual_logical":N,"modeled_physical":nphys},
        {"encoded_footprint":{"virtual_logical":2*d*d-1,"modeled_physical":-1}},note="Modeled data-plus-syndrome footprint; separate from allocated virtual width."),"consistent")
    replay_source=r["qos-r2/qec/tie_replay_receipt.json"]
    need(len(replay_source["runs"])==2 and all(a["distance"]==d and a["shots"]==100000 and a["logical_failures"]==0 for a in replay_source["runs"]),"R2 empirical provenance changed")
    return {"logical_width":N,"modeled_physical_qubits":nphys,"distance":d,"joint_upper_probability":string(joint),"joint_upper_percent":string(100*joint),
      "r2_upper_probability":string(oldbound),"budget_probability":string(budget),"headroom_probability":string(head),
      "source":"R3 exact proof, reused in R4 campaign; R2 empirical evidence reused separately","scope":"modeled_phenomenological_memory",
      "fresh_native_shots":0,"historical_memory_shots":200000,"empirical_scope":"per-memory sampled X/Z with batch-shared jitter; no IID whole-10M statistical certificate and no hardware estimate",
      "positive_ledger":pos,"negative_percent_control":neg,"physical_ledger":counts}

def arithmetic(r,analyze,replay):
    campaign=r["qos-nexus/campaign.json"]["problem"]["inputs"]["workloads"]["arith"]
    compose=r["qos-r4/engine/results/10m-integrated.json"];program=r["qos-r3/program/results/stable10m/program.json"];native=r["qos-r4/audit/offset-independent.json"]
    need(digest(program["layout"])==program["program_sha256"]==compose["source_program_sha256"],"layout provenance mismatch")
    N=integer(compose["qubits"]);tiles=program["tiles"];need(N==10000000 and len(tiles)==compose["tiles"]==campaign["offset_tiles"]==100,"layout width mismatch")
    need(digest(tiles)==compose["layout_sha256"]==campaign["layout_sha256"],"offset digest mismatch")
    for i,t in enumerate(tiles):need(t["width"]==100000 and t["offset"]==i*100000,"non-disjoint tile")
    cnt=Counter(t["template_sha256"] for t in tiles)
    metrics={v["best_sha256"]:v["best_metric"] for v in compose["checkpoints"]}
    need(set(cnt)==set(metrics)==set(compose["candidate_hashes"])==set(native["candidate_hashes"]),"identity scope mismatch")
    need(native["passed"] and native["mismatches"]==0 and native["offset_tiles"]==100 and native["actual_dirty_bit_checks"]==640000000,"native control mismatch")
    cert=[]
    for metric,total,old,nval in [("gates",compose["gates"],program["metrics"]["after"]["gates"],native["gates_replayed"]),
                                 ("toffoli_like",compose["toffoli_like"],program["metrics"]["after"]["toffoli_like"],native["ccx_replayed"])]:
        names={k:f"template_{i}" for i,k in enumerate(sorted(cnt))}
        vals={names[k]:integer(metrics[k][metric]) for k in cnt};vals.update(total=integer(total),r3=integer(old),native=integer(nval))
        bal={"tile_sum":{**{names[k]:cnt[k] for k in cnt},"total":-1},"r3_preservation":{"r3":1,"total":-1},"native_matches":{"native":1,"total":-1}}
        cert.append(record(analyze,replay,ledger("gate_count" if metric=="gates" else "toffoli_like_count",vals,bal),"consistent"))
    return {"virtual_allocated_width":N,"tiles":len(tiles),"gates":compose["gates"],"toffoli_like":compose["toffoli_like"],"native_dirty_bit_checks":native["actual_dirty_bit_checks"],
       "scope":"disjoint reversible arithmetic offsets only; no physical-QEC meaning","ledgers":cert}

def timing(row,analyze,replay):
    a=[integer(x) for x in row["r3_full_reopen_ns"]];b=[integer(x) for x in row["r4_warm_reopen_ns"]]
    need(len(a)==len(b)==2 and min(a+b)>0 and row["r3_original_to_best_anf_recomputed"] is True and row["r4_original_to_best_anf_recomputed"] is False,"timing scope changed")
    r3=Q(sum(a),2);r4=Q(sum(b),2);anchor=integer(row["anchor_issue_ns"]);delta=r3-r4
    need(r3==row["r3_median_ns"] and r4==row["r4_median_ns"] and delta>0,"timing median mismatch")
    worst=min(a)-max(b);need(worst>0,"observed ranges overlap")
    reps=math.ceil(Q(anchor,1)/delta);worst_reps=math.ceil(Q(anchor,1)/worst)
    vals={"r3_sample_0":a[0],"r3_sample_1":a[1],"r4_sample_0":b[0],"r4_sample_1":b[1],
       "r3_median":r3,"r4_median":r4,"anchor":anchor,"median_saving":delta,"amortized_margin":reps*delta-anchor}
    balances={"r3_median":{"r3_sample_0":1,"r3_sample_1":1,"r3_median":-2},"r4_median":{"r4_sample_0":1,"r4_sample_1":1,"r4_median":-2},
       "median_saving":{"r3_median":1,"r4_median":-1,"median_saving":-1},"amortization":{"median_saving":reps,"anchor":-1,"amortized_margin":-1}}
    pos=record(analyze,replay,ledger("ns",vals,balances,note="Observed host wall samples, trusted warm reopen versus full uncached proof; separate anchor."),"consistent")
    neg=record(analyze,replay,ledger("ns",{"r3":r3,"r4":r4},{"equal_latency_null":{"r3":1,"r4":-1}},
           {"r3":(min(a)-r3,max(a)-r3),"r4":(min(b)-r4,max(b)-r4)},
           note="Observed range envelope only, conditional exact equality null; not future confidence interval."),"inconsistent",manual_farkas={"1":"1","2":"1","4":"1"})
    return {"tag":row["tag"],"samples_per_arm":2,"scope":"host proof-reopen timing, not quantum or native circuit throughput",
       "r3_median_ns":string(r3),"r4_median_ns":string(r4),"anchor_once_ns":anchor,"speedup_ratio":string(r3/r4),
       "observed_savings_envelope_ns":[worst,max(a)-min(b)],"median_break_even_reopens":reps,
       "observed_range_worst_break_even_reopens":worst_reps,"statistical_claim":"not admitted: two samples per arm; no population confidence",
       "exact_ledger":pos,"observed_range_equal_latency_null":neg}

def native_baseline(r,analyze,replay):
    n=r["qos-r3/program/results/native10m.json"]
    need(n["passed"] and n["qubits"]==10000000 and n["mode"]=="mixed" and n["rounds_timed"]==2,"native baseline scope mismatch")
    arms={x["tag"]:x for x in n["arms"]};v3=arms["v3"]
    need(v3["gates"]==44379900 and v3["CCX"]==1146400 and n["wire_bit_comparisons_each"]==2560000000,"native baseline counts mismatch")
    gate_ledgers=[]
    for tag,a in arms.items():
        for k in ("gates","CCX","CX","median_ns","min_ns","max_ns","literal_gate_executions"):integer(a[k])
        need(a["min_ns"]<=a["median_ns"]<=a["max_ns"],"native timing order invalid")
        gate_ledgers.append(record(analyze,replay,ledger("gate_count",{"total":a["gates"],"ccx":a["CCX"],"cx":a["CX"]},{"arithmetic_partition":{"total":1,"ccx":-1,"cx":-1}}),"consistent"))
    # Receipt's reported median equals max for both timed rounds; do not silently relabel
    # conventional even-n median. Preserve as a labeled source statistic.
    return {"scope":"actual literal dirty-bitplane circuit replay; host timing excludes compile/load/oracle/init; no quantum hardware extrapolation",
      "timed_samples_per_arm":n["rounds_timed"],"allocated_state_bytes":n["allocated_state_bytes"],"native_candidate_reported_ns":v3["median_ns"],
      "conventional_midpoint_ns":string(Q(v3["min_ns"]+v3["max_ns"],2)),"statistic_caveat":"source reports upper median for two timed rounds; conventional midpoint differs; no inference",
      "gate_ledgers":gate_ledgers}

def run_study(repos):
    root=Path(repos["root"]).resolve();mag=Path(repos["mag"]).resolve()
    r=load_sources(root);analyze,replay=load_mag(mag)
    q=qec(r,analyze,replay);a=arithmetic(r,analyze,replay)
    ts=[timing(r[f"qos-r4/proof/output/{s}-benchmark.json"],analyze,replay) for s in ("primary","heldout")]
    nat=native_baseline(r,analyze,replay)
    refusals=[]
    for scope,kind in [("physical_hardware","analytic_upper_bound"),("modeled_phenomenological_memory","empirical_whole_10m"),("full_circuit_level","analytic_upper_bound")]:
        try:qec_claim(scope,kind)
        except ValueError:refusals.append([scope,kind])
        else:raise AssertionError("scope forgery admitted")
    assert len(refusals)==3
    out={"passed":True,"campaign_id":CAMPAIGN,"scope":"generic exact metrology: evidence reconciliation, bounded declared model and host sample envelope only",
      "sources":[{"path":p,"sha256":h} for p,h in sorted(PINS.items())]+[{"path":"metrology/"+p.split("/")[-1],"sha256":h,"repository":"psalmprax/mag-grav","revision":MAG_COMMIT} for p,h in sorted(MAG_PINS.items())],
      "qec":q,"arithmetic":a,"reopen_timing":ts,"native_baseline_timing":nat,"scope_mutations_refused":refusals}
    if "native" in repos:
        from native_validation import native_receipt
        path=Path(repos["native"]).resolve()
        n=native_receipt(path,repos["native_sha"],mag)
        out["native_candidate"]=n
        out["sources"].append({"path":str(path.relative_to(root)),"sha256":repos["native_sha"]})
    return out

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--mag",type=Path,required=True);p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    o=run_study({"root":args.root,"mag":args.mag});args.out.write_text(json.dumps(o,indent=2)+"\n")
    print(json.dumps({"passed":o["passed"],"campaign_id":o["campaign_id"],"qec_percent":o["qec"]["joint_upper_percent"],
        "timing":[{"tag":t["tag"],"break_even":t["observed_range_worst_break_even_reopens"]} for t in o["reopen_timing"]]}))
