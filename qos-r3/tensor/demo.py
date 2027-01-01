"""Reproduce the R1->R2 promotion and a new exact no-improvement attempt."""
from pathlib import Path
import tempfile,json,hashlib
import selector as s
P=Path(__file__).parent
def run():
 result=[]
 for n,m in [(100000,'none'),(100000,'single'),(10000000,'all')]:
  path=P/'checkpoints'/f'{n}-{m}.json'
  c=s.Checkpoint(path,s.descriptor(n,m));initial=s.metrics(s.descriptor(n,m))
  if c.status()['events']==0:first=c.attempt('tensor.rank2.v1')
  else:first=dict(result=c.replay()[0]['events'][0]['result'],incumbent=c.status()['incumbent'],reused=True)
  second=c.attempt('tensor.bond1.obstruction.v1');old=path.read_bytes()
  c=s.Checkpoint(path,s.descriptor(n,m));repeat=c.attempt('tensor.bond1.obstruction.v1')
  assert repeat['reused']and old==path.read_bytes()and c.status()['new_samples']==0
  result.append(dict(width=n,mode=m,origin=initial,incumbent=c.status(),promotion=first['result']['decision'],new_pass=second['result']['decision'],reopened_attempt_reused=True,checkpoint_sha256=s.sha(path),no_duplicate_sample=True))
 out=dict(passed=True,scope='strictly matched 100k and 10M phase state preparations; source- and transcript-bound archive replay plus fresh exact local basis proof; no new native shots or arbitrary circuits.',campaigns=result,source_sha256=s.sha(P/'selector.py'),tests_sha256=s.sha(P/'test_selector.py'),actual_new_sample_count=0)
 (P/'receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':run()
