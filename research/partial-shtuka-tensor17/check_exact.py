"""Fail closed on mismatched full replay inputs, error vectors or nonlinear cost."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('output',type=Path)
a=p.parse_args()
b,c=[json.loads(path.read_text()) for path in (a.baseline,a.candidate)]
checks={'width':b['width']==c['width']==900,'static_T':b['static_T']==c['static_T']==317207,
        'instructions_saved':b['ops']-c['ops']==4589,
        'same_panel':b['panel_sha256']==c['panel_sha256'],'official_score':b['official']['score']==c['official']['score'],
        'official_pass':c['official']['pass'] and c['official']['value_errors']==c['official']['phase_errors']==0,
        'same_verifier':b['verifier_sha256']==c['verifier_sha256'],'same_simulator':b['kickmix_sha256']==c['kickmix_sha256']}
rows=[]
for phase in ('stress','official'):
    x=b[phase] if phase=='stress' else b[phase]['batches']
    y=c[phase] if phase=='stress' else c[phase]['batches']
    assert len(x)==len(y)==2
    for r,s in zip(x,y):
        checks[f'{phase}_{s["sim_seed"]}']=all(r[k]==s[k] for k in ('shots','sim_seed','counts','indices','input_sha256','error_sha256','active_T_total'))
        rows.append({'panel':phase,'shots':s['shots'],'seed':s['sim_seed'],'identical':checks[f'{phase}_{s["sim_seed"]}'],
                     'active_delta':{k:s['operations'].get(k,0)-v for k,v in r['operations'].items() if s['operations'].get(k,0)!=v}})
out={'baseline_sha256':b['circuit_sha256'],'candidate_sha256':c['circuit_sha256'],
     'checks':checks,'all_pass':all(checks.values()),'rows':rows,
     'decision':'resource-improvement only; score ties, no correction of prior errors' if all(checks.values()) else 'reject'}
a.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
assert out['all_pass']
