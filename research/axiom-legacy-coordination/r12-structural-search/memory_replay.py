"""Cross-block exact fingerprint memory: relabeled actual/fresh blocks."""
from pathlib import Path
import time,json,hashlib
from structural_search import SearchMemory,optimize_block
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis
HERE=Path(__file__).parent
p=HERE/'heldout-fixture.json';f=json.loads(p.read_text());x=next(x for x in f['rows'] if x['id']=='hidden-bilinear-32');g=x['source'];n=128;rows=[]
for model in ('cold-each','shared'):
 mem=SearchMemory();s=[];c=[];traces=[];t=time.perf_counter()
 for b in range(4):
  block=[tuple([op]+[q+32*b for q in w]) for op,*w in g];s.extend(block)
  if model=='cold-each':mem=SearchMemory()
  out,r=optimize_block(block,mem);c.extend(out);traces.append({'cache_hit':r['cache_hit'],'signature':r['signature'],'initial_cost':r['initial_cost'],'final_cost':r['final_cost'],'states':r['states']})
 search_s=time.perf_counter()-t;t=time.perf_counter();cert=verify_symbolic_reversible_synthesis(n,s,c);proof_s=time.perf_counter()-t;rows.append({'model':model,'search_s':search_s,'proof_s':proof_s,'source':s,'candidate':c,'certificate':cert,'traces':traces});print(model,search_s,proof_s,[r['cache_hit'] for r in traces],flush=True)
assert rows[0]['candidate']==rows[1]['candidate'];(HERE/'memory-results.json').write_text(json.dumps({'schema':'axiom.r12-memory-replay/v1','fixture_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'rows':rows},sort_keys=True,indent=2)+'\n')
