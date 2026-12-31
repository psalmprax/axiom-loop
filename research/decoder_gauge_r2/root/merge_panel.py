"""Recover an interrupted, predetermined matched panel without resampling.
Reject missing, duplicate or wrong seed batches. No outcome-based selection.
"""
import json,sys
from pathlib import Path
import numpy as np
from native_compare import off
def main():
 output=Path(sys.argv[1]);runs=[json.loads(Path(x).read_text())for x in sys.argv[2:]]
 assert runs
 base=runs[0];keys=('source_sha256','candidate_sha256','requested_shots','seed_sequence')
 rows=[]
 for r in runs:
  assert all(r[k]==base[k]for k in keys)
  rows+=r['rows']
 rows.sort(key=lambda x:x['batch']);shots=base['requested_shots'];batch=rows[0]['shots'];assert len(rows)==shots//batch
 assert [x['batch']for x in rows]==list(range(len(rows)))and all(x['shots']==batch for x in rows)
 seeds=np.random.SeedSequence(base['seed_sequence'],pool_size=8).generate_state(8*len(rows),dtype=np.uint64).reshape(-1,2,4)
 for i,row in enumerate(rows):
  assert (row['rng'],row['simseed'])==tuple(int.from_bytes(x,'little')for x in seeds[i])
 arms=[]
 for tag in ('source','candidate'):
  k=sum(x[tag]['value_errors']+x[tag]['exclusive_phase_errors']for x in rows);T=sum(x[tag]['T']for x in rows);eps=off.clopper_pearson_upper_bound(k,shots,log2_delta=off.DEFAULT_LOG2_DELTA)
  arms.append({'tag':tag,'errors':k,'mask_errors':sum(x[tag]['mask_errors']for x in rows),'active_T_sum':T,'mean_T':T/shots,'effective_error':float(eps),'score':float(off.repetition_overhead(eps)*900**2*T/shots)if eps<1/16 else None,'instructions':sum(x[tag]['instructions']for x in rows),'seconds':sum(x[tag]['seconds']for x in rows)})
 r={**base,'shots_each':shots,'arms':arms,'matched':all(x['source']['value_indices']==x['candidate']['value_indices']and x['source']['phase_indices']==x['candidate']['phase_indices']for x in rows),'rows':rows,'recovered_interrupted_panel':True,'exact_predetermined_rng_validation':True,'source_receipts':[Path(x).name for x in sys.argv[2:]]}
 output.write_text(json.dumps(r,indent=2));print(json.dumps(arms,indent=2))
if __name__=='__main__':main()
