"""Model bounds, with conservative adaptive-prefix second-fault horizon."""
from observed_phase import *
def metric(v,arm):
 return {k:sum(n for cat,n in hist.items() if cat!='exact')/(15 if k=='CX' else 3) for k,hist in v[arm]['by_kind'].items()}
def run():
 a=json.loads((HERE/'receipt.json').read_text());b=json.loads((HERE/'parallel-receipt.json').read_text())
 c=data();B=blocks(c);rs=[b.resource() for b in B];round_cost=sum(v['prep_locations']+v['coupling_locations'] for v in rs);retry=max(v['prep_locations']+v['ancillas']+64 for v in rs)
 # If ≤1 fault so far, at most 1 flagged discarded prep and one faulty
 # full round. Among 6 observed rounds >=5 clean in at most 2 segments;
 # three equal clean reports terminate, no later than round6.
 # Thus any second fault must occur by this conservative prefix horizon:
 # one retry, 6 rounds, 64 physical recovery/idle sites.
 N2=6*round_cost+retry+64
 assert N2<a['extraction_worst_locations']
 arms={
 'R11_shared_frozen_radius2':(a['arms']['R11_shared:asap'],'old'),
 'R11_shared_specialized':(a['arms']['R11_shared:asap'],'new'),
 'R12_anchor_frozen_radius2':(a['arms']['R12_anchor_chain:asap'],'old'),
 'R12_anchor_specialized':(a['arms']['R12_anchor_chain:asap'],'new'),
 'R13_parallel_frozen_radius2':(b['selected'],'old'),
 'R13_parallel_specialized':(b['selected'],'new')}
 out={'scope':'Conservative bounded modeled failure or abort of logical layer + R9 observed extraction on clean encoded input. Good output means exact logical action with ≤2 residual physical Pauli weight modulo stabilizer; no terminal decoder oracle. R9 extraction-only single-fault contract inherited and physically sampled. All logical circuit single faults exactly classified. ≥2 event progress charged fully; independent Pauli locations, not threshold or hardware.',
      'second_fault_prefix_extraction_locations':N2,'round_locations':round_cost,'retry_locations_bound':retry,'arms':{}}
 for name,(v,h) in arms.items():
  m=N2+v['locations'];coeff=metric(v,h);out['arms'][name]={'locations':v['locations'],'ticks':v['ticks'],'CX':v['CX'],'equivalent_failure_locations':coeff,'profiles':{}}
  for label,rates in [('uniform_1e-9',{'CX':1e-9,'P8':1e-9,'idle':1e-9,'extract':1e-9}),('uniform_1e-8',{'CX':1e-8,'P8':1e-8,'idle':1e-8,'extract':1e-8}),('uniform_1e-7',{'CX':1e-7,'P8':1e-7,'idle':1e-7,'extract':1e-7}),('gate_heavy',{'CX':5e-8,'P8':3e-8,'idle':1e-9,'extract':1e-8}),('phase_heavy',{'CX':1e-8,'P8':5e-8,'idle':1e-8,'extract':1e-8}),('idle_heavy',{'CX':1e-8,'P8':1e-8,'idle':3e-8,'extract':1e-8})]:
   # Pad adaptively executed opportunities by independent dominating
   # Bernoulli noise. Exactly one bad selected logical location and no
   # other padded event is a lower bound. Tail bound uses dominating max
   # rates within same location group, tighter than a global max squared.
   h1=sum(coeff[k]*rates[k] for k in coeff)
   loc={'CX':v['CX'],'P8':v['P8'],'idle':v['idle'],'extract':N2}
   # For lower bound, replace p_i by pmax only in no-other-event factor.
   pmax=max(rates.values());lower=h1*(1-pmax)**(m-1)
   # Pair probability sum over all distinct padded opportunities
   H=sum(loc[k]*rates[k] for k in loc);pair_tail=(H*H-sum(loc[k]*rates[k]**2 for k in loc))/2
   upper=min(1,h1+pair_tail)
   out['arms'][name]['profiles'][label]={'rates':rates,'lower':lower,'upper':upper,'single_event_bad_hazard':h1,'pair_union':pair_tail}
 a=out['arms']['R13_parallel_specialized']['profiles']
 out['strict_lower_vs_upper_comparison']={}
 for baseline in ('R11_shared_specialized','R12_anchor_frozen_radius2','R12_anchor_specialized'):
  out['strict_lower_vs_upper_comparison'][baseline]={label:1-v['upper']/out['arms'][baseline]['profiles'][label]['lower'] for label,v in a.items()}
 (HERE/'comparison.json').write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps(out['strict_lower_vs_upper_comparison'],indent=2));print('N2',N2)
if __name__=='__main__':run()
