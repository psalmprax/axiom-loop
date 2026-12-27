"""Retrospective R10 admissible incumbent integration, no new holdout claim."""
import json,hashlib,time
from pathlib import Path
from parity_portfolio import compile_portfolio
from axiom_loop.quantum import reversible_designer as local
HERE=Path(__file__).parent
p=HERE.parent/'r10-reversible-arithmetic';f=p/'frozen-position-fixture.json';e=p/'position-evaluation.json';d=p/'direct-results.json';fi=json.loads(f.read_text());ev=json.loads(e.read_text());di=json.loads(d.read_text());rows=[];eb={x['name']:x for x in ev['rows']};db={x['name']:x for x in di['rows']}
for x in fi['rows']:
 n=x['n'];g=x['source'];b=x['incumbent'];bm=local.metrics(n,b);opts=[b]
 opts.extend(z['gates'] for z in eb[x['name']]['candidates'] if z['admitted'])
 if x['name'] in db:
  for arm in db[x['name']]['families'].values():
   for v in arm.values():opts.extend(z['gates'] for z in v['attempts'] if z['status']=='EXACT' and z['metrics']['ccx']<=bm['ccx'])
 b=min(opts,key=lambda c:local.score(n,c));s=compile_portfolio(n,g,b);s.update({'id':x['name'],'source':g,'prior_candidates':len(opts)});rows.append(s);print(x['name'],s['status'],s['baseline_metrics']['weighted_cost'],s['selected_metrics']['weighted_cost'],flush=True)
 (HERE/'r10-replay-results.json').write_text(json.dumps({'schema':'axiom.r11-r10-retrospective/v1','source_receipts':{k.name:hashlib.sha256(k.read_bytes()).hexdigest() for k in (f,e,d)},'rows':rows},sort_keys=True,indent=2)+'\n')
