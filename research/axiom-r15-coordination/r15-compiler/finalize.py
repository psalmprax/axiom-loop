import json,time,hashlib
from pathlib import Path
from joint_chart import capture,metrics,verify
from phase_bank import bank_candidate
from phase_float import optimize_float
P=Path(__file__).parent;R=P.parent/'AXIOM-R14';a=json.load(open(R/'r14-compiler/phase-receipt.json'))['rows'];arms=['phase-receipt.json','selective-receipt.json','atom-receipt.json','float-receipt.json'];data={k:{x['id']:x for x in json.load(open(P/k))['rows']} for k in arms};rows=[]
for x in a:
 if not x['family'].startswith('actual_R'):continue
 n=x['n'];g=[tuple(q) for q in x['gates']];m0=metrics(n,g);c=g;bm=m0;kind='R14';options=[]
 def admit(name,q):
  global c,bm,kind
  m=metrics(n,q);eligible=all(m[z]<=m0[z] for z in ('cx','native','entanglers','depth','t'));options.append({'method':name,'metrics':m,'eligible':eligible})
  if eligible and tuple(m[z] for z in ('entanglers','t','native','depth'))<tuple(bm[z] for z in ('entanglers','t','native','depth')):c=q;bm=m;kind=name
 for k,d in data.items():
  if x['id'] in d:
   t=d[x['id']];admit(k+':'+t['method'],[tuple(q) for q in t['gates']])
 # Recompose promising selective quotient routes with phase-floating/cancel;
 # cap expensive dense re-synthesis by using the already verified arm only.
 if kind.startswith(('selective','atom')) and n<=64:
  cc,rec=optimize_float(n,c);admit(kind+'+phase-float',cc)
 cert=verify(n,g,c) if all(q[0] in ('CX','SWAP','P8','CZ','CCZ') for q in g) else {'retained_exact':c==g}
 rows.append({'id':x['id'],'n':n,'family':x['family'],'baseline':m0,'selected':bm,'method':kind,'gates':c,'certificate':cert,'options':options,'additional_global_phase':x['additional_global_phase']});print(x['id'],m0['native'],bm['native'],m0['cx'],bm['cx'],m0['depth'],bm['depth'],kind,flush=True)
 (P/'selected-receipt.json').write_text(json.dumps({'rows':rows},sort_keys=True,indent=2)+'\n')
# Explicit alternative: save lowest-depth tested simultaneous bank chart
# for largest artifact, with all additional CX paid; not default selected.
x=next(x for x in a if x['id']=='r6-5');g=[tuple(q) for q in x['gates']];n=x['n'];q=data['phase-receipt.json'][x['id']];cand=min(q['trace'],key=lambda t:(t['metrics']['depth'],t['metrics']['cx']));p={ms[0]:c for (op,ms),c in capture(n,g)[1].items()};seed=150019+cand['id'] if not cand.get('refined') else 150019+100+cand['id'];c,det=bank_candidate(n,p,cand['pivot_wires'],seed=seed,cheap=not cand.get('refined'));assert metrics(n,c)==cand['metrics'];cert=verify(n,g,c);(P/'pareto-alternative.json').write_text(json.dumps({'id':x['id'],'baseline':metrics(n,g),'alternative':metrics(n,c),'default_selected':False,'reason':'higher CX/entangler count, intentionally not promoted','gates':c,'certificate':cert,**det},indent=2)+'\n')
