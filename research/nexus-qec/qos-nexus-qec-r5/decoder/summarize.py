import json,hashlib
from pathlib import Path
from study import PLAN,PROBLEM,PINS,OLD,sha,OUT
from scipy.stats import binomtest
def summarize():
    rows=[];missing=[]
    for i,plan in enumerate(PLAN):
        p=OUT/f'panel-{i}.json'
        if not p.exists():missing.append(i);continue
        row=json.loads(p.read_text())
        if (row['distance'],row['basis'],row['noise'],row['shots'],row['seed'])!=plan:raise ValueError('panel plan mismatch')
        rows.append(row)
    paired_alpha=.05/(len(PLAN)*3)
    # Strongest prior defaults: d3 exact order2; d5 correlated. Also
    # compare all three controls; never drop regressions.
    by=[]
    for r in rows:
        default='order2' if r['distance']==3 else 'correlated'
        pair=r['paired_order3'][default];win=pair['baseline_only_failure']>pair['candidate_only_failure'] and pair['p_one_sided']<paired_alpha
        by.append({'plan_index':r['plan_index'],'default':default,'default_failures':r['failures'][default],'candidate_failures':r['failures']['order3'],
                   'significant_accuracy_gain':win,'promotion':'accuracy-oriented stress d3 challenger; default runtime retained' if win and r['distance']==3 and r['noise']=='stress' else 'no default promotion'})
    out={'passed':bool(rows),'complete_panel':not missing,'missing_plan_indices':missing,'problem_id':PROBLEM,
      'scope':'exact physical categorical odds truncated to 0/1/2/3 locations; actual repeated noisy circuit samples full-order; d3,d5 only; no physical calibration or tiny failure guarantee',
      'planned_panels':PLAN,'sources':{str((OLD/p).relative_to(OUT.parents[1])):h for p,h in PINS.items()},'source_files':{k:sha(OUT/k) for k in ('study.py','api.py','order3.cpp','order3_unpruned.cpp','test_order3.py')},
      'panel_sha256':{f'panel-{r["plan_index"]}.json':sha(OUT/f'panel-{r["plan_index"]}.json') for r in rows},'rows':rows,
      'actual_distinct_shots':sum(r['shots'] for r in rows),'paired_familywise_alpha':paired_alpha,'admission':by,
      'runtime_scope':'mixed pruned/unpruned exact kernel versions, both tested; joint order2/order3 timing includes query dedup/setup, no runtime superiority claim',
      'duplicate_replays_not_counted':'same seed nominal d5 Z duplicate; byte-identical predictions, not separate independent shots'}
    (OUT/'receipt.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')
    print('complete',not missing,'missing',missing,'shots',out['actual_distinct_shots'])
    for r,a in zip(rows,by):print(r['plan_index'],r['failures'],a['significant_accuracy_gain'])
if __name__=='__main__':summarize()
