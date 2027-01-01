from pathlib import Path
import hashlib,json
P=Path(__file__).parent;R=P.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads((P/p).read_text())
def run():
 s,g,m,v=map(load,['search.json','codes.json','large_matrix.json','validate.json']);z=s['selected'];assert all(x['passed']for x in [s,g,m,v]);assert v['joint_scaled']*10**23<=v['scale'] and v['joint_scaled']<=z['joint_scaled'];assert z['total']==85470744
 files=['codes.py','codes.json','search.py','search.json','large_matrix.py','large_matrix.json','matrices.py','decoder.py','native.cpp','validate.py','validate.json','REPORT.md','receipt.py']
 out=dict(passed=True,scope='Actual exact nonprimitive BCH CSS concatenated destructive endpoint; no active noisy circuit model or full size shots.',target='1e-23',footprint_target_met=False,selected={k:v for k,v in z.items()if k!='types'},selected_types=[{k:v for k,v in x.items()if k!='roots'}for x in z['types']],search_counts=s['counts'],base_geometry_counts=g['counts'],native_and_resource=v,source_prior_arithmetic_sha256=sha(R/'qos-nexus-qec/rate-bound/bch_codes.py'),local_source_hashes={x:sha(P/x)for x in files},analytically_covered_binary_patterns_per_basis=f"2^{z['data']}",no_new_full_width_quantum_shots=True)
 cp=R/'qos-nexus-qec-r4/campaign.json'
 if cp.exists():out['campaign_sha256']=sha(cp);out['campaign_id']=json.loads(cp.read_text())['problem_id']
 (P/'receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
