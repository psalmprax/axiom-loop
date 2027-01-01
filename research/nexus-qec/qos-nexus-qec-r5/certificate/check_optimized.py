"""Independent Stim explanation cross-check of each categorical location profile."""
from collections import Counter,defaultdict
from pathlib import Path
import json,hashlib
from schedule import optimized_circuit
from pair_projection import project_locations,selection,graph
P=Path(__file__).parent
def run(b,d):
 c,loc=optimized_circuit(b,d);q,ids,info,rows=project_locations(c)
 selected,_,_=selection(c);other=defaultdict(Counter)
 domain={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15}
 count=0
 for e in c.explain_detector_error_model_errors():
  ts=[t.dem_target for t in e.dem_error_terms]
  ds=tuple(sorted(selected[t.val] for t in ts if t.is_relative_detector_id() and t.val in selected));l=sum(t.is_logical_observable_id() for t in ts)%2
  if not ds:assert not l;continue
  for x in e.circuit_error_locations:
   assert len(x.stack_frames)==1
   t=x.instruction_targets;k=(x.stack_frames[0].instruction_offset,t.target_range_start,t.target_range_end)
   other[k][ds,l]+=15//domain[t.gate];count+=1
 canonical=lambda row:tuple(sorted(row.items()))
 expected=Counter(canonical(x) for x in rows if x)
 actual=Counter(canonical(x) for x in other.values())
 assert actual==expected
 sums=Counter()
 for row in other.values():sums.update(row)
 assert sums==q
 assert count==info['total_alternatives']-info['zero_projected_alternatives']
 csha=hashlib.sha256(str(c).encode()).hexdigest()
 r=json.loads((P/f'optimized-{b}{d}.json').read_text())
 assert csha==r['r1_circuit_sha256'] and json.loads(json.dumps(info))==r['projection']
 return {'passed':True,'basis':b,'distance':d,'circuit_sha256':csha,'nonzero_categorical_locations':len(other),'total_locations':len(rows),'nonzero_alternatives':count,'unique_location_profiles':len(actual),'full_location_profile_multiset_matches':True,'scope':'independent Stim physical fault explanations, grouped by flattened instruction and target range; exact equality of projected per-location category distributions, not merely aggregate edges'}
if __name__=='__main__':
 ans=[run(b,13) for b in 'xz']
 (P/'independent-optimized.json').write_text(json.dumps(ans,indent=2,sort_keys=True));print(json.dumps(ans))
