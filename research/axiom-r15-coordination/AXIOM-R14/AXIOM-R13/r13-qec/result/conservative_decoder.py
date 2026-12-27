"""A risk guard: admit high syndrome only if every modeled one-fault branch
with that observation has the same Pauli-correctable action. Ambiguous new
syndromes remain explicit abstentions. Existing low-weight contract stays locked."""
from observed_phase import *
def fit_safe(records,ph,c):
 map0,counts,cache=fit(records,ph,c)
 action_classes=defaultdict(set)
 for r in records:
  s,lab,p=effective(r,c,ph,cache);action_classes[s].add(lab)
 safe=dict(c.corrections)
 for s,p in map0.items():
  if s not in safe and len(action_classes[s])==1 and None not in action_classes[s]:safe[s]=p
 return safe,counts,cache,action_classes
def run():
 c=data();a=json.loads((HERE/'receipt.json').read_text());b=json.loads((HERE/'parallel-receipt.json').read_text());comp=json.loads((HERE/'comparison.json').read_text());N=comp['second_fault_prefix_extraction_locations']
 arms={'R12_anchor':json.loads((HERE/'selected-schedule.json').read_text()),'R13_parallel':json.loads((HERE/'parallel-schedule.json').read_text())}
 out={'scope':__doc__,'arms':{}}
 for name,L in arms.items():
  ph,rs=signatures(L,c);corr,counts,cache,classes=fit_safe(rs,ph,c);prior=classify(rs,ph,c,c.corrections,cache);new=classify(rs,ph,c,corr,cache)
  for v in (prior,new):v['single_fault_equivalent_failure_locations']=float(v['single_fault_equivalent_failure_locations'])
  # Safe high-syndrome repair cannot add silent wrong outputs compared
  # to the old decoder: the accepted new class is unique and correct.
  assert new['events'].get('wrong_Pauli_logical',0)==prior['events'].get('wrong_Pauli_logical',0)
  assert new['events'].get('non_Pauli_logical',0)==prior['events'].get('non_Pauli_logical',0)
  loc=Counter(r[0][1] for r in rs);m=N+sum(loc[k]//(15 if k=='CX' else 3) for k in loc);p=1e-8;h=new['single_fault_equivalent_failure_locations']*p
  out['arms'][name]={'old':prior,'safe':new,'new_unambiguous_syndromes':len(corr)-len(c.corrections),'new_ambiguous_syndromes':sum(len(v)>1 or None in v for k,v in classes.items() if k not in c.corrections),'bounds_p1e-8':{'lower':h*(1-p)**(m-1),'upper':h+math.comb(m,2)*p*p}}
  if name=='R13_parallel':
   (HERE/'parallel-safe-decoder.json').write_text(json.dumps({str(s):[str(x),str(z)] for s,(x,z) in corr.items() if s not in c.corrections},sort_keys=True,separators=(',',':'))+'\n')
   out['arms'][name]['physical_replay']=physical_replay(L,rs,ph,c,corr,blocks(c),202701159)
 out['strict_reduction_vs_R12_same_guard']=1-out['arms']['R13_parallel']['bounds_p1e-8']['upper']/out['arms']['R12_anchor']['bounds_p1e-8']['lower']
 (HERE/'safe-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':run()
