"""Private-input replay for the bounded nonlinear transport scan."""
from pathlib import Path
import hashlib,json,subprocess
PINS={
 "cost52":"69125120a53eb04af8608ce6626d51e6113b1404700ccb1cded67519147945df",
 "cost58":"66927a3a273f74a9ae43ee24be2f00cc3547c25e9c6b34644fe401d78c192f7b",
 "r39plus":"b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09",
 "kickmix":"c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e",
}

def sha(path):
 with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def run_study(repos):
 base=Path(__file__).parent
 out=Path(repos["study_output"]).resolve()
 out.mkdir(parents=True,exist_ok=True)
 for key,pin in PINS.items():
  if sha(repos[key])!=pin:raise ValueError(f"{key} input pin mismatch")
 models=("ccx","mixed","phase","relation")
 for model in models:
  subprocess.run(["g++","-O3","-std=c++17",str(base/f"scan_{model}.cpp"),"-o",str(out/f"scan_{model}")],check=True)
 subprocess.run(["python3.13",str(base/"controls.py"),str(repos["kickmix"]),str(out)],check=True)
 controls=[]
 for name in ("cancel","merge","fanout","sink","mixed","phase_merge"):
  scanner="phase" if name=="phase_merge" else "mixed"
  tsv=out/f"control-{name}.tsv"
  report=subprocess.check_output([str(out/f"scan_{scanner}"),str(out/f"control-{name}.kmb"),str(tsv)],text=True)
  rows=tsv.read_text().splitlines()
  if len(rows)!=2 or rows[1].split("\t")[2]!=name:raise ValueError(f"control missed: {name}")
  controls.append({"kind":name,"scan":report.strip()})
 scans={}
 for tag in ("cost52","cost58","r39plus"):
  scans[tag]={}
  for model in models:
   tsv=out/f"{tag}-{model}.tsv"
   report=subprocess.check_output([str(out/f"scan_{model}"),str(repos[tag]),str(tsv)],text=True)
   (out/f"{tag}-{model}.log").write_text(report)
   scans[tag][model]={"scan":report.strip(),"candidate_rows":len(tsv.read_text().splitlines())-1,"tsv_sha256":sha(tsv)}
 result={"passed":True,"scope":"bounded full-stream affine/dual-frame nonlinear candidate search; native matched signed synthetic local controls; candidate rows are proposals, not admitted full-circuit improvements","sources":PINS,"controls":controls,"native_controls":json.loads((out/"control-results.json").read_text()),"scans":scans,"complete_decoder_promoted":False}
 (out/"native-ccx-results.json").write_text(json.dumps(result,sort_keys=True,indent=2))
 return result
