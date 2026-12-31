"""Private native R3 point-locator component: pinned authorized inputs only."""
from pathlib import Path
import subprocess,sys,json,shutil
from .orchestrator import file_sha

def check_receipt(result,out):
    if result["width"]!=887 or result["complete_decoder"] or result["admitted"]:
        raise ValueError("component escaped scope")
    if result["total_lanes"]!=8624 or result["actual_support_checks"]!=384 or result["actual_positive_root_checks"]!=48:
        raise ValueError("native replay coverage differs")
    if any(row["value_errors"] or row["ancilla_errors"] or row["phase_errors"]for row in result["rows"]):
        raise ValueError("native signed replay failed")
    if result["omissions_detected"]<48 or result["direct_scan_diagnostic_T"]<10_000_000:
        raise ValueError("negative control or cost accounting missing")
    for row in result["cost"]:
        f=out/f"point-{row['point']}-roundtrip.kmb"
        if row["width"]!=887 or file_sha(f)!=row["sha256"]:raise ValueError("native circuit commitment mismatch")
    poly=json.loads((out/"terminal-poly-audit.json").read_bytes())
    return poly

def run_study(repos):
    out=Path(repos["study_output"]).resolve();out.mkdir(parents=True,exist_ok=True)
    root=Path(repos["artifacts"]).resolve();p=Path(__file__).with_name("terminal_point_r3.py")
    pins=json.loads(Path(__file__).with_name("r3-artifact-pins.json").read_bytes())
    for name,want in pins.items():
        f=(root/name).resolve()
        if not f.is_relative_to(root) or not f.is_file() or file_sha(f)!=want:raise ValueError("private artifact missing/changed")
    python=shutil.which("python3.13")
    if not python:raise ValueError("pinned native simulator requires Python 3.13")
    proc=subprocess.run([python,str(p),str(root),"--out",str(out)],capture_output=True,timeout=420)
    (out/"native-replay.log").write_bytes(proc.stdout+proc.stderr)
    if proc.returncode:raise ValueError("native replay refused: "+proc.stderr.decode(errors="replace")[-2000:])
    result=json.loads((out/"terminal-point-receipt.json").read_bytes())
    poly=check_receipt(result,out)
    return {**result,"passed":True,"polynomial_audit":poly,"sources":[{"path":"axiom_loop/nexus/"+x,"sha256":file_sha(Path(__file__).with_name(x))}for x in ("quantum_r3.py","terminal_point_r3.py","r3-artifact-pins.json")]}
