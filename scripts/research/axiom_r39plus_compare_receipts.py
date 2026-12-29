"""Recompute paired result comparisons from the immutable JSON receipts."""
from pathlib import Path
import argparse,hashlib,json
def main():
    a=argparse.ArgumentParser();a.add_argument("folder",type=Path);args=a.parse_args();p=args.folder
    def load(name):return json.loads((p/(name+".json")).read_text())
    b=load("r39-core-receipt");bs=load("r39-stratified");ba=load("prior-synthetic-kickmix")
    rows={}
    for arm,synthetic in (("r45","r45-synthetic-kickmix"),("r39plus","r39plus-synthetic-kickmix"),("r39plus-safe","r39plus-safe-synthetic-kickmix")):
        c=load(arm+"-core-receipt");cs=load(arm+"-stratified");ca=load(synthetic)
        for k in ("seed","salt","batch_size","num_shots","verifier_sha256","kickmix_sha256"):assert b["identity"][k]==c["identity"][k]
        assert bs["panel_sha256"]==cs["panel_sha256"] and bs["sim_seed"]==cs["sim_seed"]
        assert ba["input_sha256"]==ca["input_sha256"] and ba["sim_seed"]==ca["sim_seed"]
        left,right=load("r39-core-checkpoint"),load(arm+"-core-checkpoint")
        assert [x["task"] for x in left["completed"]]==[x["task"] for x in right["completed"]]
        for r,s in zip(bs["rows"],cs["rows"]):assert (r["error_positions"],r["error_values"],r["expected_phase"])==(s["error_positions"],s["error_values"],s["expected_phase"])
        mask=lambda data,key:hex(sum(int(r[key])<<i for i,r in enumerate(data["rows"])))
        rows[arm]={"circuit_sha256":c["identity"]["circuit_sha256"],"core_status":c["status"],"core_value_errors":c["value_errors"],
          "core_phase_errors":c["phase_errors"],"core_score":c["score"],"active_toffoli_equal":b["toffoli_count"]==c["toffoli_count"],
          "matched_batches":len(left["completed"]),"case_rows_exactly_equal":bs["rows"]==cs["rows"],
          "case_row_mismatches":sum(r!=s for r,s in zip(bs["rows"],cs["rows"])),"stratified_value_mask":mask(cs,"value_error"),
          "stratified_raw_phase_mask":mask(cs,"raw_phase_error"),"synthetic_phase_bits_equal":ba["phase_bits"]==ca["phase_bits"],
          "synthetic_value_bits_equal":ba["restoration_failure_bits"]==ca["restoration_failure_bits"],
          "executed_cx":c["shot_operation_counts"]["CX"],"executed_cx_reduction_fraction":1-c["shot_operation_counts"]["CX"]/b["shot_operation_counts"]["CX"]}
    sample=load("google-sample-stratified")
    assert sample["panel_sha256"]==bs["panel_sha256"]
    out={"baseline_hash":b["identity"]["circuit_sha256"],"baseline_core_score":b["score"],"baseline_executed_cx":b["shot_operation_counts"]["CX"],
        "baseline_stratified_weights":[{"weight":w,"cases":len(a),"value_errors":sum(r["value_error"] for r in a),
          "exclusive_phase_errors":sum(r["raw_phase_error"] and not r["value_error"] for r in a)} for w in range(36)
          for a in [[r for r in bs["rows"] if r["weight"]==w]]],
        "google_sample_stratified":{"value_errors":sample["value_errors"],"raw_phase_errors":sample["raw_phase_errors"],
          "shots":sample["shots"],"mean_toffoli_like":sample["mean_toffoli_like"]},"comparisons":rows}
    assert rows["r39plus-safe"]["case_rows_exactly_equal"] and rows["r39plus-safe"]["synthetic_phase_bits_equal"] and rows["r39plus-safe"]["synthetic_value_bits_equal"]
    assert rows["r45"]["case_rows_exactly_equal"] and rows["r39plus"]["core_status"]=="FAIL_OFFICIAL_ERROR_BOUND"
    (p/"paired-comparisons.json").write_text(json.dumps(out,indent=2)+"\n")
    print("verified exact paired inputs, matched task seeds, diagnostic masks and case-level outcomes")
if __name__=="__main__":main()
