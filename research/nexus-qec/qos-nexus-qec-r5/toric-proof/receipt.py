from pathlib import Path
import hashlib,json
from fractions import Fraction
import sys
sys.set_int_max_str_digits(0)
P=Path(__file__).parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads((P/p).read_text())
def run():
 c=load('../campaign.json');assert c['problem_id']=='f98df877d33d4c09769c70c07ba445105d7e71d52ca947d010db630be5d1b588'
 d4=load('d4.json')['rows'];d6=load('d6.json')['rows'];a=load('audit.json');p=load('pairs.json');rows=d4+d6;assert len(rows)==4 and all(r['passed']and not r['decoder']['single_edge_failures']for r in rows) and a['passed']and p['passed']
 out=dict(passed=True,campaign_id=c['problem_id'],campaign_sha256=sha(P.parent/'campaign.json'),scope='Exact native periodic independent categorical circuit-location graph projection and weighted two-parity MWPM bound, any optimal tie for cycle argument, evaluated decode_batch for exact pair coefficient. Not full correlated decoder or hardware.',bounds=[dict(distance=r['distance'],basis=r['basis'],physical=r['modeled_physical'],lanes=2,cycle_upper=r['bound']['cycle_upper'],per_block_upper=r['per_block_both_logicals_upper'],actual_projected_block_shots=r['decoder']['actual_projected_block_shots'],actual_projected_block_failures=r['decoder']['actual_projected_block_failures'])for r in rows],pair_upper_d4=p['rows'],actual_graph_edge_tests=sum(r['decoder']['actual_unique_edge_tests']for r in rows),actual_projected_block_shots=sum(r['decoder']['actual_projected_block_shots']for r in rows),actual_physical_location_rows_independently_verified=sum(r['actual_all_locations_compared']for r in a['rows']),actual_independent_matching_tests=sum(r['independent_matching_checks']['tests']for r in a['rows']),minimum_weight_tie_interface_differences=sum(r['independent_matching_checks']['minimum_weight_tie_interface_parity_differences']for r in a['rows']),target_1e_23_certified=False,source_pins={x:sha(P.parent/x)for x in ['geometry/toric.py','core/joint.py','extraction/schedule.py']},local_hashes={x:sha(P/x)for x in ['projection.py','bound.py','d4.json','d6.json','audit.py','audit.json','pairs.py','pairs.json','REPORT.md','receipt.py']})
 (P/'receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
