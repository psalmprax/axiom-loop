"""Private native R4 terminal guard proof and selected point recompiler."""
from pathlib import Path
import subprocess,sys,json,shutil,hashlib
HERE=Path(__file__).resolve().parent
def file_sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def check_receipt(result,out):
    if not result.get("passed") or result["width"]!=887 or result["complete_decoder"] or result["admitted"]:
        raise ValueError("component escaped scope")
    if result["total_lanes"]!=14768 or result["fresh_legal_actual_checks"]<2000 or len(result["fresh_legal_orbit_labels"])!=256:
        raise ValueError("fresh/native replay coverage differs")
    if any(row["value_errors"] or row["ancilla_errors"] or row["phase_errors"]for row in result["rows"]):
        raise ValueError("native signed replay failed")
    if result["omissions_detected"]<48 or result["hmr_omissions_detected"]<=0 or result["zero_nB_guard_refusals"]<2000:
        raise ValueError("negative controls missing")
    if result["r2_base_cost"]!=19872 or result["r2_new_cost"]!=14332:
        raise ValueError("R2 cost accounting differs")
    if result["endpoint_anf_steps"]!=32 or result["endpoint_anf_bit_checks"]!=1536:
        raise ValueError("endpoint proof coverage differs")
    if result["inverse_invariant_checks"]<2400 or result["direct_scan_diagnostic_T"]<10_000_000:
        raise ValueError("invariant or honest direct scan accounting missing")
    for row in result["cost"]:
        f=out/f"r4-redundant-point-{row['point']}-roundtrip.kmb"
        if row["width"]!=887 or row["baseline_roundtrip_T"]!=22640 or row["roundtrip_T"]!=17033 or row["T_removed"]!=5607 or file_sha(f)!=row["sha256"]:
            raise ValueError("native circuit commitment or measured reduction mismatch")
    poly=json.loads((out/"terminal-poly-audit.json").read_bytes())
    proof=json.loads((out/"endpoint-anf-receipt.json").read_bytes())
    norm=json.loads((out/"normalizer-basis-receipt.json").read_bytes())
    if poly["steps"]!=1536 or poly["nonunit_steps"]!=0 or poly["explicit_singular_collision_controls"]!=51:raise ValueError("polynomial audit failed")
    if not proof["passed"] or proof["bit_checks"]!=1536:raise ValueError("endpoint ANF proof missing")
    if not norm["passed"] or norm["lanes"]!=53248 or any(r["value_errors"]or r["ancilla_errors"]or r["phase_errors"]for r in norm["rows"]):
        raise ValueError("normalizer basis audit failed")
    return poly,proof,norm
def run_study(repos):
    out=Path(repos["study_output"]).resolve();out.mkdir(parents=True,exist_ok=True)
    root=Path(repos["artifacts"]).resolve();p=HERE/"terminal_redundant_r4.py"
    pins=json.loads((HERE/"r4-quantum-artifact-pins.json").read_bytes())
    for name,want in pins.items():
        f=(root/name).resolve()
        if not f.is_relative_to(root) or not f.is_file() or file_sha(f)!=want:raise ValueError("private artifact missing/changed: "+name)
    python=shutil.which("python3.13")
    if not python:raise ValueError("pinned native simulator requires Python 3.13")
    proc=subprocess.run([python,str(p),str(root),"--out",str(out)],capture_output=True,timeout=420)
    (out/"native-replay.log").write_bytes(proc.stdout+proc.stderr)
    if proc.returncode:raise ValueError("native replay refused: "+proc.stderr.decode(errors="replace")[-2000:])
    result=json.loads((out/"terminal-redundant-receipt.json").read_bytes())
    if result["pins"]!=pins:raise ValueError("runner artifact commitment differs")
    poly,proof,norm=check_receipt(result,out)
    return {**result,"passed":True,"polynomial_audit":poly,"endpoint_proof":proof,"normalizer_basis":norm,"sources":[{"path":"axiom_loop/nexus/"+x,"sha256":file_sha(HERE/x)}for x in ("quantum_r4.py","terminal_redundant_r4.py","prove_endpoint.py","prove_normalizer.py","r4-quantum-artifact-pins.json")]}
if __name__=="__main__":
    print(json.dumps(run_study({"artifacts":sys.argv[1],"study_output":sys.argv[2]}),sort_keys=True))
