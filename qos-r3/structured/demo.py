import json,tempfile,argparse
from pathlib import Path
from structured import *
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 a.output.mkdir(parents=True,exist_ok=True);rows=[]
 for n in (100000,10000000):
  for b in ('x','z'):
   d=descriptor('ghz',n,'chain',b);path=a.output/f'ghz{n}-{b}.json'
   require(not path.exists(),'use fresh output directory for demo')
   c=Checkpoint(path,d);before=c.status();e=c.attempt('ghz.balance.v1');assert not e['skipped']and e['result']['decision']=='admit'
   plateau=c.attempt('ghz.balance.v1');assert plateau['result']['decision']=='inapplicable'
   del c
   c=Checkpoint(path,d);s=c.attempt('ghz.balance.v1');assert s['skipped']and s['events']==2
   rows.append(dict(before=before,after=c.status(),restart_skipped=True,descriptor_bytes=len(canon(d))))
  d=descriptor('phase',n,'sandwich');path=a.output/f'phase{n}.json'
  require(not path.exists(),'use fresh output directory for demo')
  c=Checkpoint(path,d);before=c.status()
  # Initially incompatible pass is recorded; restart skips it.
  e=c.attempt('phase.complement.v1');assert e['result']['decision']=='inapplicable'
  del c
  c=Checkpoint(path,d);assert c.attempt('phase.complement.v1')['skipped']
  e=c.attempt('phase.chart.v1');assert e['result']['decision']=='admit'
  # Same pass now has new incumbent and can be evaluated; 10M improves.
  e=c.attempt('phase.complement.v1');assert e['result']['decision']==('reject_tradeoff'if n==10000000 else'inapplicable')
  plateau=c.attempt('phase.complement.v1')
  del c
  c=Checkpoint(path,d);s=c.attempt('phase.complement.v1');assert s['skipped']
  rows.append(dict(before=before,after=c.status(),restart_skipped=True,descriptor_bytes=len(canon(d)),prior_incompatible_pass_retried_on_new_incumbent=True))
 # Separate explicitly weighted-policy checkpoint, preserving the Pareto one.
 d=descriptor('phase',10000000,'sandwich');path=a.output/'phase10000000-weighted.json'
 c=Checkpoint(path,d,policy='weighted-multiwire');initial_weighted=c.status()
 assert c.attempt('phase.complement.v1')['result']['decision']=='inapplicable'
 del c
 c=Checkpoint(path,d,policy='weighted-multiwire')
 assert c.attempt('phase.complement.v1')['skipped']
 assert c.attempt('phase.chart.v1')['result']['decision']=='admit'
 assert c.attempt('phase.complement.v1')['result']['decision']=='admit'
 assert c.attempt('phase.complement.v1')['result']['decision']=='inapplicable'
 del c
 c=Checkpoint(path,d,policy='weighted-multiwire');assert c.attempt('phase.complement.v1')['skipped']
 weighted=dict(before=initial_weighted,after=c.status(),explicit_depth_tradeoff=True,not_default_incumbent=True)
 out=dict(passed=True,weighted_policy_alternative=weighted,number_of_workloads=len(rows),actual_fresh_sample_shots=0,logical_gate_expansions=0,restart_skips=len(rows)+4,workloads=rows,scope='pinned structured preparation proof admission; previous actual execution receipts revalidated, no fresh backend sampling')
 write_atomic(a.output/'receipt.json',out);print(json.dumps(out,indent=2))
if __name__=='__main__':main()
