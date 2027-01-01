from pathlib import Path
import json,hashlib
P=Path(__file__).parent;R=P.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n):return json.loads((P/n).read_text())
def run():
 s=load('search.json');a=load('asymmetric.json');l=load('lane-transfer.json');c=load('certify.json')
 assert all(x['passed']for x in [s,a,l,c]);q=l['selected'];assert q['joint_scaled']*10**8<=l['scale']and q['total']<=367244874
 assert l['source_lane_receipt_sha256']==sha(R/'qos-nexus-qec-r2/lane/receipt.json')
 campaign=json.loads((R/'qos-nexus-qec-r2/campaign.json').read_text());cid=hashlib.sha256(json.dumps(campaign['problem'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest();assert cid==campaign['problem_id']=='8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756'
 files=['search.py','search-union.py','search.json','asymmetric.py','asymmetric.json','lane_transfer.py','lane-transfer.json','certify.py','certify.json','receipt.py','README.md']
 result=dict(passed=True,campaign_id=cid,campaign_sha256=sha(R/'qos-nexus-qec-r2/campaign.json'),scope='Separate ideal 13-round accumulated data + terminal flip destructive endpoint, no active/noisy-extraction claim. Dependent lane-aware Hamming/BCH hybrid meets footprint and joint target; strict GTC-inclusive no target-footprint admission. Hamming t1 BCH equivalence disclosed.',local_source_hashes={x:sha(P/x)for x in files},selected=q,scale=l['scale'],source_lane_receipt_sha256=l['source_lane_receipt_sha256'],source_matrix_pins=c['source_matrix_pins'],source_prior_geometry_sha256=sha(R/'qos-nexus-qec/geometry/receipt.json'),source_prior_bch_sha256=sha(R/'qos-nexus-qec/rate-bound/output/rate-bound-receipt.json'),actual_search_counts=s['counts'],actual_asymmetric_strict_gtc_counts=a['counts'],actual_dependent_lane_search_counts=l['counts'],best_whole_block_hamming_bch=s['best'][0],best_whole_block_strict_gtc=s['strict_gtc'][0],actual_prefix=c['explicit_selected_prefix'],actual_native_table_rows=c['actual_first_level_native_table_rows_independently_replayed'],actual_correlated_child_error_cases=c['actual_BCH_Hamming_correlated_child_error_cases'],actual_outer_lane_decodes=c['actual_outer_logical_lane_decodes'],actual_gauge_visits=c['actual_gauge_visits'],extraction_profiles=c['profiles'],no_new_full_width_shots=True,analytical_binary_masks_per_basis=f"2^{q['data']}")
 (P/'receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result['selected']['total'])
if __name__=='__main__':run()
