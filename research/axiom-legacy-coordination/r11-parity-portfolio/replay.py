"""Revalidate all emitted candidates against frozen exact baselines."""
import json,hashlib,time
from pathlib import Path
from parity_portfolio import compile_portfolio
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis
HERE=Path(__file__).parent
rows=[]
for name in ('results.json','r10-replay-results.json'):
 for x in json.loads((HERE/name).read_text())['rows']:
  r=compile_portfolio(x['n'],x['source'],x['baseline']);assert r['selected']==[tuple(g) for g in x['selected']];assert r['selected_metrics']==x['selected_metrics'];assert r['certificate']['absolute_phase_preserved'];rows.append({'id':x['id'],'origin':name,'status':r['status'],'selected_metrics':r['selected_metrics'],'certificate':r['certificate'],'proof_seconds':r['total_s']});print(x['id'],r['status'],flush=True)
(HERE/'final-replay.json').write_text(json.dumps({'schema':'axiom.r11-final-replay/v1','source_sha256':hashlib.sha256((HERE/'parity_portfolio.py').read_bytes()).hexdigest(),'rows':rows},sort_keys=True,indent=2)+'\n')
