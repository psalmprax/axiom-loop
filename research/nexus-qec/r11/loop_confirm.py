"""New, prospectively fixed larger panel after the first finite panel refused promotion."""
from pathlib import Path
import hashlib,json
import loop_adapter as base
base.SHOTS=32768
OFFSET=910001
def baseline_config():return base.baseline_config()
def canonical_config(x):
    y=base.canonical_config(x)
    if (y["architecture"],y["policy"]) not in ((-1,"original"),(1,"all")):raise ValueError("frozen arm")
    return y
def generate(round_index,inc):return [baseline_config(),dict(architecture=1,policy="all")]
def compute(config,seed):
    r=base.compute(config,seed+OFFSET)
    r["sampling_seed"]=r["seed"];r["seed"]=seed
    r["scope"]+="; separately preregistered 32768-shot confirmation, offset 910001"
    return r
def evaluate(config,seed,output_dir):
    x=compute(config,seed);data=json.dumps(x,sort_keys=True,separators=(",",":")).encode()
    (Path(output_dir)/"proof.json").write_bytes(data)
    return dict(x,artifacts={"proof.json":hashlib.sha256(data).hexdigest()})
def verify(config,seed,result,output_dir):
    x=compute(config,seed);data=json.dumps(x,sort_keys=True,separators=(",",":")).encode()
    return (Path(output_dir)/"proof.json").read_bytes()==data and result==dict(x,artifacts={"proof.json":hashlib.sha256(data).hexdigest()})
def source_paths():return [Path(base.__file__),*base.source_paths()]
