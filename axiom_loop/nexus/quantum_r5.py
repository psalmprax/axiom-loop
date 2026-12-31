"""Private R5 native amplitude/dual retirement at 887Q and 889Q."""
from pathlib import Path
import subprocess,sys,json,shutil,hashlib
HERE=Path(__file__).resolve().parent
def file_sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def check_receipt(result,out,width):
    if not result.get("passed") or result["width"]!=width or result["complete_decoder"] or result["admitted"]:
        raise ValueError("component escaped scope")
    if result["total_lanes"]!=11076 or result["support_membership_checks"]!=1824 or result["exact_amplitude_root_checks"]!=54 or result["omitted_amplitude_detected"]!=42:
        raise ValueError("native amplitude coverage differs")
    if any(row["value_errors"] or row["ancilla_errors"] or row["phase_errors"]for row in result["rows"]):raise ValueError("native signed replay failed")
    if result["native_inverse_lanes"]!=16384 or result["native_inverse_T"]!=(664 if width==887 else 286):raise ValueError("inverse oracle scope/cost mismatch")
    if width==889 and result["inverse_omitted_hmr_detected"]<=0:raise ValueError("clean inverse phase debt control not detected")
    exp=30772 if width==887 else 29252
    scan=39889956 if width==887 else 36760620
    if result["naive_scan_T_lower_accounting"]!=scan:raise ValueError("scan cost mismatch")
    if result["shared_polynomial_slot_budget"]["helper_bits"]!=width-878:raise ValueError("nominal slot accounting mismatch")
    for row in result["cost"]:
        f=out/f"r5-amplitude-point-{row['point']}-roundtrip.kmb"
        if row["width"]!=width or row["roundtrip_T"]!=exp or file_sha(f)!=row["sha256"]:raise ValueError("native commitment or measured cost mismatch")
    proof_a=json.loads((out/"endpoint-a-anf-receipt.json").read_bytes());proof_b=json.loads((out/"endpoint-anf-receipt.json").read_bytes())
    norm=json.loads((out/"normalizer-basis-receipt.json").read_bytes())
    poly=json.loads((out/"terminal-poly-audit.json").read_bytes())
    retirement=json.loads((out/"dual-retirement-receipt.json").read_bytes())
    inverse=json.loads((out/"inverse-oracle-receipt.json").read_bytes())
    if not all(x["passed"]and x["bit_checks"]==1536 for x in (proof_a,proof_b)):raise ValueError("endpoint proof missing")
    if norm["lanes"]!=53248 or not norm["passed"]:raise ValueError("normalizer basis audit missing")
    if inverse["clean_helpers"]!=(9 if width==887 else 11) or inverse["dirty_helpers"]!=(2 if width==887 else 0)or inverse["native_T"]!=result["native_inverse_T"]:raise ValueError("width-specific inverse accounting mismatch")
    if not retirement["passed"] or retirement["selected_clean_bits"]!=24 or retirement["lanes"]!=3692 or retirement["joint_roundtrip_T"]!=(27740 if width==887 else 26228):raise ValueError("dual retirement accounting mismatch")
    if any(not(r["both_words_zero_selected"]and r["unselected_preserved"]and r["roundtrip_phase_restored"])for r in retirement["rows"]):raise ValueError("dual retirement rejected")
    return {"endpoint_a_proof":proof_a,"endpoint_b_proof":proof_b,"normalizer_basis":norm,"polynomial_audit":poly,"dual_retirement":retirement,"inverse_oracle":inverse}
def run_study(repos):
    out=Path(repos["study_output"]).resolve();out.mkdir(parents=True,exist_ok=True)
    root=Path(repos["artifacts"]).resolve();pins=json.loads((HERE/"r5-quantum-artifact-pins.json").read_bytes())
    for name,want in pins.items():
        f=(root/name).resolve()
        if not f.is_relative_to(root) or not f.is_file()or file_sha(f)!=want:raise ValueError("private artifact missing/changed: "+name)
    python=shutil.which("python3.13")
    if not python:raise ValueError("pinned simulator requires Python 3.13")
    results={}
    for width in (887,889):
        dst=out/str(width);dst.mkdir(exist_ok=True)
        proc=subprocess.run([python,str(HERE/"terminal_amplitude_r5.py"),str(root),"--out",str(dst),"--width",str(width)],capture_output=True,timeout=420)
        (dst/"native-replay.log").write_bytes(proc.stdout+proc.stderr)
        if proc.returncode:raise ValueError("native replay refused: "+proc.stderr.decode(errors="replace")[-2000:])
        result=json.loads((dst/"amplitude-r5-receipt.json").read_bytes())
        if result["pins"]!=pins:raise ValueError("runner artifact commitment differs")
        extras=check_receipt(result,dst,width)
        results[str(width)]={**result,**extras}
    a,b=results["887"],results["889"]
    if a["rows"]!=b["rows"]:raise ValueError("887/889 native actual test outcomes differ")
    return {"passed":True,"scope":"Native per-point dynamic physical-amplitude phase and dual endpoint retirement, with actual 889Q lower-cost helper path; no full decoder promotion.","complete_decoder":False,"admitted":False,"widths":[887,889],"887":a,"889":b,"comparison":{"point_T_887":30772,"point_T_889":29252,"inverse_T_887":664,"inverse_T_889":286,"point_T_removed":1520},"sources":[{"path":"axiom_loop/nexus/"+x,"sha256":file_sha(HERE/x)}for x in ("quantum_r5.py","terminal_amplitude_r5.py","prove_endpoint.py","prove_endpoint_a.py","prove_normalizer.py","r5-quantum-artifact-pins.json")]}
if __name__=="__main__":print(json.dumps(run_study({"artifacts":sys.argv[1],"study_output":sys.argv[2]}),sort_keys=True))
