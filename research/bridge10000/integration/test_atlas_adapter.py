from pathlib import Path
import json,copy
from atlas_adapter import certify_atlas,verify_atlas,digest
P=Path(__file__).parent
rows=json.load(open(P.parent/'lattice/cases.json'));valid=[r for r in rows if r['status']=='pass']
checks=[]
for i in range(64):
    r=valid[(i*19)%len(valid)];s=r['input']['local_charts'];c=certify_atlas(s);assert verify_atlas(s,c)
    old=r['minimal_atlas'];assert c['integral_hnf']==r['certificate']['integral_hnf'] and c['minimal_conductor']==old['minimal_conductor'] and c['minimal_rational_denominator']==old['minimal_denominator']
    bad=copy.deepcopy(c);bad['minimal_conductor']+=1;bad['certificate_sha256']=digest({k:v for k,v in bad.items()if k!='certificate_sha256'});assert not verify_atlas(s,bad)
    checks.append({'id':r['id'],'spec_sha256':c['source_sha256'],'minimal_conductor':c['minimal_conductor'],'minimal_rational_denominator':c['minimal_rational_denominator'],'tamper_rejected':True})
(P/'atlas-api-receipt.json').write_text(json.dumps({'cases':len(checks),'prior_case_replays_not_new_swarm_ids':True,'tamper_rejections':len(checks),'rows':checks},indent=2)+'\n');print('64 exact atlas adapter replays and tamper refusals')
