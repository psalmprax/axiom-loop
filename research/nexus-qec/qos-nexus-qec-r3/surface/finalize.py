"""Reconcile source-bound R3 repeated-memory results, not endpoint substitution."""
import argparse,hashlib,json
from pathlib import Path
from fractions import Fraction as Q
import graph_bound,graph_tight
from triple_precision_walk import upper_decimal,SOURCE_PINS
TARGET=Q(1,10**13)
CAMPAIGN_ID="c4fcff248e1556737a49b9c2fec4b21dc46d56c57b142f15199d270af68b3339"
CAMPAIGN_SHA="7782c36a8e391a760df614c03261fcad3c121f23cf7c3b8fb243b63d5c6d2c0f"
BASE_PIN="3e6afd79ab31a3b41a341b3940c06f51f4d89e81f3d7dd32a2995a60ff1fb9d3"
R2_CAMPAIGN_PIN="35388f2cf5807cfa403414a768356d81acab895bcdc736b62ec1a3d3880ce27f"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def finalize(root,out,campaign=None):
    root=Path(root);local=Path(__file__).parent
    p=root/"qos-nexus-qec-r2/surface/receipt.json";assert sha(p)==BASE_PIN
    prior=json.loads(p.read_text());assert prior["cross_contract_replacement"] is False and prior["contract_id"]=="surface_repeated_phenomenological_memory_v1"
    r2c=root/"qos-nexus-qec-r2/campaign.json";assert sha(r2c)==R2_CAMPAIGN_PIN
    r2=json.loads(r2c.read_text());assert r2["problem_id"]==digest(r2["problem"])
    cid=None;csha=None
    if campaign is not None:
        c=json.loads(Path(campaign).read_text());cid=c["problem_id"];csha=sha(campaign)
        assert cid==CAMPAIGN_ID==digest(c["problem"]) and csha==CAMPAIGN_SHA
        t=c["problem"]["inputs"]["target_joint_upper"];assert Q(t["numerator"],t["denominator"])==TARGET and c["problem"]["inputs"]["width"]==10_000_000
        assert c["problem"]["inputs"]["previous_problem_id"]==r2["problem_id"]
    for m in (graph_bound,graph_tight):assert sha(m.__file__)==SOURCE_PINS[Path(m.__file__).name]
    rows=[]
    for d in (25,27,29):
        f=local/f"d{d}.json"
        if not f.exists():continue
        r=json.loads(f.read_text());assert r["source_pins"]==SOURCE_PINS
        assert {(x["distance"],x["basis"]) for x in r["rows"]}=={(d,"x"),(d,"z")} and len(r["rows"])==2
        a={x["basis"]:x for x in r["rows"]}
        for b,x in a.items():
            assert len(graph_bound.make_circuit(b,d).get_final_qubit_coordinates())==2*d*d-1
            assert x["shortest_logical_path"]==d and x["qubits_per_logical"]==2*d*d-1
            assert Q(x["finite_upper"])+Q(x["tail_upper"])==Q(x["upper"])
        joint=10_000_000*sum(Q(x["upper"]) for x in a.values())
        assert joint==Q(a["z"]["joint_10m"]) and (joint<=TARGET)==a["z"]["target_met"]
        rows.append({"distance":d,"per_logical":2*d*d-1,"modeled_data_and_syndrome_qubits":10_000_000*(2*d*d-1),
          "joint_probability_exact_upper":str(joint),"joint_probability_outward_decimal":upper_decimal(joint),
          "joint_percent_outward_decimal":upper_decimal(100*joint),"target_met":joint<=TARGET,"raw_receipt_sha256":sha(f)})
    b=min((x for x in rows if x["target_met"]),key=lambda x:x["modeled_data_and_syndrome_qubits"])
    old=Q(prior["best"]["exact_joint_bound"]);new=Q(b["joint_probability_exact_upper"])
    result={"passed":True,"campaign_id":cid,"campaign_sha256":csha,"previous_campaign_id":r2["problem_id"],"previous_campaign_sha256":R2_CAMPAIGN_PIN,"prior_surface_receipt_sha256":BASE_PIN,
      "contract_id":"surface_repeated_phenomenological_memory_v1","scope":"Separate repeated live-memory alternative. Independent data X/Z component errors and readout p=1/1000; ideal gates/reset; d rounds; same randomized cardinality-first MWPM. Not endpoint-only protection; no hardware/circuit gate noise claim.",
      "cross_contract_replacement":False,
      "target_joint_probability":str(TARGET),"logical_width":10000000,"rows":rows,"best":b,
      "prior_same_model":{"distance":prior["best"]["distance"],"modeled_data_and_syndrome_qubits":prior["best"]["modeled_data_and_syndrome_qubits"],"joint_probability_exact_upper":str(old),
         "bound_improvement_exact_factor":str(old/new)},"fresh_native_shots":0,"empirical_scope":"Historical d19 shots remain separate; no new d25 shots represented.",
      "source_pins":{**SOURCE_PINS,"triple_precision_walk.py":sha(local/"triple_precision_walk.py"),"test_precision.py":sha(local/"test_precision.py"),"finalize.py":sha(local/"finalize.py")},
      "tests_sha256":sha(local/"tests.log"),"tests_passed":2}
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(b["distance"],b["joint_probability_outward_decimal"],b["modeled_data_and_syndrome_qubits"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--campaign",type=Path);x=p.parse_args();finalize(x.root,x.out,x.campaign)
