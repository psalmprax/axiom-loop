from pathlib import Path
import json,hashlib
P=Path(__file__).parent;R=P.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n):return json.loads((P/n).read_text())
def run():
 matrices=load('matrices.json');gauge=load('gauged-matrices.json');s=load('search.json');t=load('search-14.json');a=load('accounting-gauged.json');replay=load('replay.json');rg=load('replay-gauged.json');probe=load('gtc-probe.json')
 assert all(x['passed']for x in [matrices,gauge,s,t,a,replay,rg])
 assert gauge['source_matrix_sha256']==sha(P/'matrices.json')
 campaign=json.loads((R/'qos-nexus-qec/campaign.json').read_text());cid=hashlib.sha256(json.dumps(campaign['problem'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
 assert cid==campaign['problem_id']=='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116'
 ps=['probe.py','probe.log','gtc-probe.json','matrices.py','matrices.json','search.py','search.json','search-14.json','gauge.py','gauged-matrices.json','accounting.py','accounting.json','accounting-gauged.json','replay.py','replay.json','replay-gauged.json','README.md','receipt.py','search.log','accounting.log']
 out=dict(passed=True,campaign_id=cid,campaign_file_sha256=sha(R/'qos-nexus-qec/campaign.json'),scope='Separate ideal-syndrome/data-only and fixed 13-round destructive final-readout memory contracts; no incumbent distance-round MWPM promotion/noisy gate claim.',sources=matrices['sources'],local_files={p:sha(P/p)for p in ps},actual_GTC_candidate_families=len(probe),actual_GTC_low_weight_syndrome_records=sum(r['distance_X']['enumerated']+r['distance_Z']['enumerated']for r in probe),actual_search_sequences_per_contract=s['actual_sequences_tested'],actual_coset_trials=gauge['actual_coset_visits'],data_only=s['selected'],fixed_13round_endpoint=t['selected'],scale=s['scale'],ideal_13cycle_union_upper_scaled=13*s['selected']['joint_error_upper_scaled'],accounting=a,base_and_small_decoder_replay=replay,gauged_base_and_small_decoder_replay=rg,analytical_error_coverage=a['candidates'][0]['analytic_pattern_coverage'],no_full_width_quantum_shots=True)
 (P/'receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(out['data_only']['total'],out['fixed_13round_endpoint']['total'],out['actual_GTC_low_weight_syndrome_records'])
if __name__=='__main__':run()
