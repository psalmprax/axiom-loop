from pathlib import Path
import hashlib,json
P=Path(__file__).parent;R=P.parents[1]
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads((P/p).read_text())
def run():
 s=load('study.json');g=load('catalogue.json');assert s['passed'] and len(s['rows'])==4 and g['actual_valid']==1981
 files=['adapter.py','lattice.py','study.py','study.json','catalogue.json','test_geometry.py','tests.log','REPORT.md','receipt.py'];rows=s['rows'];summ=[]
 for i in range(0,4,2):
  a,b=rows[i:i+2];assert a['config']['kind']=='planar_pair' and b['config']['kind']=='twisted_periodic';assert a['distance']==b['distance'] and a['resources']['logical_lanes']==b['resources']['logical_lanes']==2;assert a['seed']==b['seed'] and a['config']['rounds']==b['config']['rounds']==8
  assert b['resources']['physical_qubits']<a['resources']['physical_qubits'] and all(b['strata'][k]['fails']<=a['strata'][k]['fails'] for k in a['strata'])
  summ.append(dict(distance=a['distance'],physical=[a['resources']['physical_qubits'],b['resources']['physical_qubits']],block_failures=[a['empirical_error']['fails'],b['empirical_error']['fails']],block_shots=a['empirical_error']['shots'],strata=[a['strata'],b['strata']]))
  for x in (a,b):
   assert x['local_hashes']['adapter.py']==hashfile(P/'adapter.py') and x['local_hashes']['lattice.py']==hashfile(P/'lattice.py');rel=f"study-output/{x['distance']}-{x['config']['kind']}/geometry-evidence.json";assert x['artifacts']['geometry-evidence.json']==hashfile(P/rel);files.append(rel)
 out=dict(passed=True,scope=s['scope'],catalogue=g,comparisons=summ,actual_two_lane_block_shots=sum(x['empirical_error']['shots']for x in rows),actual_logical_outcomes=2*sum(x['empirical_error']['shots']for x in rows),source_pins=rows[0]['source_pins'],local_hashes={x:hashfile(P/x)for x in files},target_1e_23_certified=False)
 c=P.parent/'campaign.json'
 if c.exists():out['campaign_id']=json.loads(c.read_text())['problem_id'];out['campaign_sha256']=hashfile(c)
 (P/'receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
