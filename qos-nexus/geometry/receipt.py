from pathlib import Path
import json,hashlib
from decimal import Decimal
P=Path(__file__).parent;R=P.parents[1];old=R/'qos-r2/tensor'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def parse(p):
 d={}
 for line in p.read_text().splitlines():
  xs=line.split()
  if xs[0]=='AMP':continue
  d[xs[0]]={k:(int(v)if v.isdigit()else v)for k,v in zip(xs[1::2],xs[2::2])}
 return d
def make_receipt():
 src=json.loads((old/'receipt-rank2.json').read_text());br=json.loads((P/'bridge-receipt.json').read_text());ind=json.loads((P/'independent.json').read_text())
 assert src['passed']and br['passed']and ind['passed']and src['raw_10m_measurement_sha256']==ind['actual'][0]['measurement_sha256']and src['raw_10m_rank2_state_ids_sha256']==ind['actual'][0]['state_sha256']
 assert br['source_rank2_receipt_sha256']==sha(old/'receipt-rank2.json')=='914cab41e5f8b49667c85374d875dffdcd0b542262cd8bc49a9d9d4597e453c0'
 n=parse(P/'run10m.log');o=parse(old/'run10m.log');keys=['BUILD_PRE','BUILD_POST','AMPLITUDE_PRE','AMPLITUDE_POST','NORM','CUTS','SAMPLE']
 a=sum(Decimal(o[k]['seconds'])for k in keys);b=sum(Decimal(n[k]['seconds'])for k in keys)
 for k in ['amplitude_visits','right_visits','cut_visits','measurement_visits','logical_uninterned_bytes']:assert n['FINAL'][k]==o['FINAL'][k]
 assert n['CUTS']['entangled']==9999999 and n['FINAL']['max_bond']==2 and n['FINAL']['source_gates']==src['source_gates_unchanged'] and n['FINAL']['site_id_array_bytes']==n['FINAL']['right_id_array_bytes']==0
 assert n['SAMPLE']['random_bits']==o['SAMPLE']['random_bits'] and n['SAMPLE']['nonuniform']==o['SAMPLE']['nonuniform']
 source_files=['bridge.py','orbit_stream.cpp','verify.py','receipt.py','chart.txt','bridge-receipt.json','independent.json','run10m.log','run100k.log','run100k-single.log','run100k-fresh.log','README.md']
 result=dict(passed=True,campaign_id=br['campaign_id'],scope='Exact matched finite Frobenius address chart of frozen connected 100k/10M ideal tensor state; same state and output distribution; actual constant-memory all-site execution, no arbitrary 10M circuit or hardware claim.',source_state_sha256=src['raw_10m_rank2_state_ids_sha256'],candidate_state_sha256=ind['actual'][0]['state_sha256'],source_measurement_sha256=src['raw_10m_measurement_sha256'],candidate_measurement_sha256=ind['actual'][0]['measurement_sha256'],source_receipt_sha256=sha(old/'receipt-rank2.json'),sources=br['sources'],local_source_hashes={x:sha(P/x)for x in source_files},baseline_tensor_data_hashes={x:sha(old/x)for x in ['tables.txt','template-bank.json','layout.txt','run10m.log','receipt-rank2.json']},bridge_receipt_sha256=sha(P/'bridge-receipt.json'),independent_receipt_sha256=sha(P/'independent.json'),old_native=o,new_native=n,matched_stage_seconds=dict(old=str(a),new=str(b),speedup=str(a/b)),old_peak_rss_bytes=o['FINAL']['peak_rss_bytes'],new_peak_rss_bytes=n['FINAL']['peak_rss_bytes'],actual_measurement_bytes_independently_replayed=ind['actual_total_measurement_bytes'],actual_state_id_bytes_compared=ind['actual_total_state_bytes'],actual_finite_normal_candidates=br['actual_normal_bases'],actual_nonzero_generators_covered=br['actual_nonzero_generators_covered'],actual_dual_checks=br['actual_dual_checks'],actual_shtuka_gauge_checks=br['actual_scoped_semilinear_gauge_checks'],actual_native_modes=ind['actual'],new_source_gate_count=src['source_gates_unchanged'],minimum_max_bond=2)
 (P/'receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result['matched_stage_seconds'])
 return result
if __name__=='__main__':make_receipt()
