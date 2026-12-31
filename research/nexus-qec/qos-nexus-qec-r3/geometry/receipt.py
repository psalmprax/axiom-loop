from pathlib import Path
import json,hashlib
P=Path(__file__).parent;R=P.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n):return json.loads((P/n).read_text())
def run():
 s=load('search.json');g=load('codes.json');m=load('matrices.json');d=load('decoder.json');a=load('accounting.json');t=load('refined-tail.json')
 assert all(x['passed']for x in [s,g,m,d,a,t]);q=s['selected'];assert q['total']==a['total']<=88_489_917 and t['joint_scaled']*10**13<=t['scale']
 assert m['source_prior_arithmetic_sha256']==sha(R/'qos-nexus-qec/rate-bound/bch_codes.py')
 c=json.loads((R/'qos-nexus-qec-r3/campaign.json').read_text());cid=hashlib.sha256(json.dumps(c['problem'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
 assert cid==c['problem_id']=='c4fcff248e1556737a49b9c2fec4b21dc46d56c57b142f15199d270af68b3339'
 files=['codes.py','codes.json','search.py','search.json','matrices.py','matrices.json','decoder.py','decoder.json','refine.py','refined-tail.json','accounting.py','accounting.json','README.md','receipt.py']
 out=dict(passed=True,campaign_id=cid,campaign_sha256=sha(R/'qos-nexus-qec-r3/campaign.json'),scope='Exact quantum punctured CSS candidate, fixed ideal endpoint separate X/Z 13 independent data windows plus terminal readout, no active/noisy-extraction guarantee.',selected=q,exact_refined_tail=t,resource_accounting=a,actual_geometry_search_counts=s['counts'],actual_base_geometry_counts=g['counts'],actual_decoder_cases=d,source_prior_arithmetic_sha256=m['source_prior_arithmetic_sha256'],matrix_artifact_sha256=sha(P/'matrices.json'),local_source_hashes={x:sha(P/x)for x in files},analytical_binary_masks_per_basis=f"2^{q['data']}",no_new_full_width_quantum_shots=True)
 (P/'receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out['selected']['total'])
if __name__=='__main__':run()
