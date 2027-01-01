"""Reproduce the two frozen 100k Python-Random transcripts exactly."""
from pathlib import Path
import json,sys,hashlib,time
P=Path(__file__).parent
from compile_rank2 import Rank2,ExactMPS,BASE
def run():
 original=json.loads((BASE/'benchmark-100k.json').read_text());c=Rank2();out=[]
 for mode,seed,sha in [('none',20261231154230,original['measurement_sha256']),('single',20261231154231,original['interference_test']['measurement_sha256'])]:
  _,ids=c.state(100000,mode);s=ExactMPS(100000,max_bond=2);s.s=[c.T[i]for i in ids];assert s.norm_is_one();assert s.count_entangled_cuts()==99999
  t=time.monotonic();shot,met=s.sample_z(1,seed,return_metrics=True);elapsed=time.monotonic()-t;got=hashlib.sha256(shot[0]).hexdigest();assert got==sha,(got,sha)
  out.append(dict(mode=mode,width=100000,seed=seed,measurement_sha256=got,baseline_match=True,measurement_seconds=round(elapsed,6),measurement_metrics=met))
 (P/'archived100k-replay.json').write_text(json.dumps(dict(passed=True,transcripts=out),sort_keys=True,indent=2)+'\n');print(out)
if __name__=='__main__':run()
