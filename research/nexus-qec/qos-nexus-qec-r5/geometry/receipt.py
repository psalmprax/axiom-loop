from pathlib import Path
import hashlib,json
P=Path(__file__).parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def run():
 c=load(P.parent/'campaign.json');assert c['problem_id']=='f98df877d33d4c09769c70c07ba445105d7e71d52ca947d010db630be5d1b588'
 g=load(P/'runs.json');f=load(P/'footprint.json');s=load(P/'faults.json');assert len(g['runs'])==len(f['runs'])==24 and len(s['rows'])==6
 def counts(rows):return dict(actual_block_shots=sum(r['shots']for r in rows),actual_logical_outcomes=sum(r['shots']*r['logical_lanes']for r in rows),runs=len(rows))
 comps=[]
 for i in range(0,len(f['runs']),2):
  a,b=f['runs'][i:i+2];assert a['pair']==b['pair'] and a['basis']==b['basis']and a['p']==b['p']and a['rounds']==b['rounds']==13 and a['kind']=='rotated_planar'and b['kind']=='rotated_periodic'
  assert b['physical_per_lane']<a['physical_per_lane']
  comps.append(dict(pair=a['pair'],basis=a['basis'],p=a['p'],physical_per_lane=[a['physical_per_lane'],b['physical_per_lane']],planar_lane_failures=a['lanes'][0]['failures'],periodic_lane_failures=[x['failures']for x in b['lanes']],strict_both_lanes_lower=all(x['failures']<a['lanes'][0]['failures']for x in b['lanes'])))
 out=dict(passed=True,campaign_id=c['problem_id'],campaign_sha256=sha(P.parent/'campaign.json'),scope='Exact periodic rotated toric CSS and observed repeated categorical circuit-noise memory comparisons with periodic connectivity, not a physical/hardware or extreme-tail proof.',same_distance=counts(g['runs']),fixed_13_rounds_lower_footprint=counts(f['runs']),fixed_13_comparisons=comps,actual_single_signatures=sum(x['single']['cases']for x in s['rows']),actual_single_signature_failures=sum(x['single']['failures']for x in s['rows']),actual_pair_signatures=sum(x['pair_random']['cases']for x in s['rows']if x['pair_random']),actual_pair_signature_failures=sum(x['pair_random']['failures']for x in s['rows']if x['pair_random']),local_source_hashes={x:sha(P/x)for x in ['toric.py','run.py','runs.json','footprint.py','footprint.json','faults.py','faults.json','test_geometry.py','tests.log','REPORT.md','receipt.py']},target_1e_23_certified=False)
 (P/'receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
