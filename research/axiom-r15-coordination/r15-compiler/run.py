import json,time,sys,hashlib
from pathlib import Path
from phase_bank import *
P=Path(__file__).parent;R=P.parent/'AXIOM-R14';a=json.load(open(R/'r14-compiler/phase-receipt.json'))['rows'];rows=[]
for x in a:
 if not x['family'].startswith('actual_R'):continue
 n=x['n'];g=[tuple(q) for q in x['gates']];t=time.perf_counter()
 if all(q[0] in ('CX','SWAP','P8','CZ','CCZ') for q in g):c,r=optimize_bank(n,g,search=8 if n>=32 else 4)
 else:c=g;r={'method':'unsupported retained','baseline':metrics(n,g),'selected':metrics(n,g),'trace':[]}
 r.update({'id':x['id'],'n':n,'family':x['family'],'gates':c,'elapsed_s':time.perf_counter()-t,'additional_global_phase':x['additional_global_phase']});rows.append(r);print(x['id'],r['baseline']['cx'],r['selected']['cx'],r['baseline']['depth'],r['selected']['depth'],r['method'],round(r['elapsed_s'],2),flush=True);(P/'phase-receipt.json').write_text(json.dumps({'rows':rows},sort_keys=True,indent=2)+'\n')
