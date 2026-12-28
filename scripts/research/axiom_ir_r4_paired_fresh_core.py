"""Matched fresh full-parameter DQI diagnostic using user's exact simulator core.
Not the official 102400-shot CLI or a leaderboard score. Common seeds intentionally
avoid candidate-derived RNG changes; measurement draws may be reordered by HMR motion.
"""
import argparse,hashlib,json,sys,time
from pathlib import Path
from collections import Counter
class Done(Exception):pass
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('official');p.add_argument('source');p.add_argument('candidate');p.add_argument('receipt');p.add_argument('--shots',type=int,default=8192);p.add_argument('--batch',type=int,default=2048);a=p.parse_args();root=Path(a.official).resolve();sys.path[:0]=[str(root/'kickmix'),str(root/'verifiers/dqi')]
 import kickmix as km,verify_submission_dqi as v
 assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
 assert sha(v.__file__)=='f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65'
 if a.shots<=0 or a.batch<=0 or a.shots%a.batch:raise ValueError('invalid fixed shots')
 seed=int(hashlib.sha256(b'AXIOM-IR-R4-fixed-fresh-hmr-paired-20261228-v1').hexdigest(),16)
 original_hash=v._circuit_sha256;spec=v.ProblemSpecDQI(m=4095,n=70,degree=12,r=2016,num_shots=a.shots);arms=[]
 for name,path in [('source',a.source),('candidate',a.candidate)]:
  identity=sha(path);rows=[];start=time.monotonic();c=km.Circuit.from_file(path)
  def checked_hash(circuit):
   actual=original_hash(circuit)
   if actual!=identity:raise ValueError('canonical bytes differ')
   return actual
  def run(fn,tasks,workers):
   for i,task in enumerate(tasks):
    row=fn(task);rows.append({'task':list(task),'result':row});print(name,i+1,len(tasks),row[:3],flush=True)
   raise Done
  v._circuit_sha256=checked_hash;v._run_parallel=run
  try:v.verify(c,spec,seed=seed,batch_size=a.batch,max_workers=1)
  except Done:pass
  else:raise ValueError('unexpected return')
  value=sum(x['result'][0] for x in rows); phase=sum(x['result'][1] for x in rows); cost=sum(x['result'][2] for x in rows)/a.shots; counts=Counter()
  for x in rows:counts.update(x['result'][3])
  upper=v.clopper_pearson_upper_bound(value+phase,a.shots,log2_delta=-128)
  arms.append(dict(arm=name,sha256=identity,qubits=c.num_qubits,instructions=len(c),static_toffoli_like=c.operation_statistics().num_toffoli_like,value_errors=value,phase_errors=phase,effective_error_upper=upper,mean_toffoli_like=cost,operation_counts=dict(counts),seconds=time.monotonic()-start,rows=rows));del c
  Path(a.receipt).write_text(json.dumps(dict(scope='Fresh matched simulator-core diagnostic only, not official full verification',seed=seed,shots_per_arm=a.shots,batch=a.batch,arms=arms),indent=2)+'\n')
 assert [x['task'] for x in arms[0]['rows']]==[x['task'] for x in arms[1]['rows']]
 print('matched fresh diagnostic complete',flush=True)
if __name__=='__main__':main()
