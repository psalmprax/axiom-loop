import json,time,hashlib,sys
from pathlib import Path
from structural_search import compile_structural,SearchMemory
HERE=Path(__file__).parent
p=HERE.parent/'r11-parity-portfolio';mem=SearchMemory();rows=[]
for name in ('results.json','r10-replay-results.json'):
 for x in json.loads((p/name).read_text())['rows']:
  r=compile_structural(x['n'],x['source'],x['selected'],memory=mem);r.update({'id':x['id'],'origin':name,'source':x['source']});rows.append(r);print(x['id'],r['status'],r['baseline_metrics']['weighted_cost'],r['selected_metrics']['weighted_cost'],round(r['elapsed_s'],3),r['cache'],flush=True)
  (HERE/'results.json').write_text(json.dumps({'schema':'axiom.r12-structural-search/v1','source_receipts':{k:hashlib.sha256((p/k).read_bytes()).hexdigest() for k in ('results.json','r10-replay-results.json')},'rows':rows},sort_keys=True,indent=2)+'\n')
