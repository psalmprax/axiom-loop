"""Private R6 native shared-bank local head update and schedule."""
from pathlib import Path
import subprocess,sys,json,shutil,hashlib
HERE=Path(__file__).resolve().parent
def sha(p):
 with open(p,"rb")as f:return hashlib.file_digest(f,"sha256").hexdigest()
def check_receipt(r,out,w):
 if not r["passed"] or r["width"]!=w or r["complete_decoder"] or r["admitted"] or r["lanes"]!=1824:raise ValueError("scoped native local bank result invalid")
 if len(r["rows"])!=6 or any(v["value_errors"]or v["ancilla_errors"]or v["phase_errors"]for v in r["rows"]):raise ValueError("native signed local replay failed")
 for v in r["rows"]:
  if v["actual_selected"]!=48 or v["zero_unit_refusals"]!=32 or v["scalar_cases"]<32 or v["selector_refusals"]<120:raise ValueError("unit or selector controls differ")
  if sha(out/f"local-head-{v['window']}-q{w}.kmb")!=v["sha256"] or sha(out/f"local-head-{v['window']}-q{w}-inverse.kmb")!=v["inverse_sha256"]:raise ValueError("native commitment mismatch")
 s=json.loads((out/"schedule-r6-receipt.json").read_bytes())
 if not s["passed"] or len(s["rows"])!=32 or s["helper_bits"]!=w-878:raise ValueError("schedule accounting missing")
 return s
def run_study(repos):
 out=Path(repos["study_output"]).resolve();out.mkdir(parents=True,exist_ok=True)
 root=Path(repos["artifacts"]).resolve();pins=json.loads((HERE/"r6-quantum-artifact-pins.json").read_bytes())
 for name,h in pins.items():
  f=(root/name).resolve()
  if not f.is_relative_to(root)or not f.is_file()or sha(f)!=h:raise ValueError("private artifact missing/changed: "+name)
 python=shutil.which("python3.13")
 if not python:raise ValueError("native simulator requires Python3.13")
 results={}
 for w in (887,889):
  dst=out/str(w);dst.mkdir(exist_ok=True)
  proc=subprocess.run([python,str(HERE/"bank_r6.py"),str(root),"--out",str(dst),"--width",str(w)],capture_output=True,timeout=420)
  (dst/"native-replay.log").write_bytes(proc.stdout+proc.stderr)
  if proc.returncode:raise ValueError("native bank refused: "+proc.stderr.decode(errors="replace")[-2000:])
  r=json.loads((dst/"local-head-r6-receipt.json").read_bytes())
  if r["pins"]!=pins:raise ValueError("pin commitment differs")
  s=check_receipt(r,dst,w);results[str(w)]={**r,"schedule":s}
 return {"passed":True,"scope":"Native conditional local polynomial head update and exact inverse at 887Q and 889Q, 32-step static accounting. Composed last-three-head native probe refused; no complete decoder or score.","admitted":False,"complete_decoder":False,"composed_chain_passed":False,"widths":[887,889],"887":results["887"],"889":results["889"],"sources":[{"path":"axiom_loop/nexus/"+x,"sha256":sha(HERE/x)}for x in ("quantum_r6.py","bank_r6.py","prove_endpoint.py","prove_endpoint_a.py","prove_normalizer.py","r6-quantum-artifact-pins.json")]}
if __name__=="__main__":print(json.dumps(run_study({"artifacts":sys.argv[1],"study_output":sys.argv[2]}),sort_keys=True))
