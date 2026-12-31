"""Aggregate actual independent nonlinear-rank screens and source-bound native receipts.
No claim that readback aggregation reruns expensive scans; those commands are in RANK-R3.md.
"""
from pathlib import Path
import hashlib,json
P=Path(__file__).parent

def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ints(s):
 x=s.split();return {x[i]:int(x[i+1])for i in range(0,len(x),2)}
def run_study(repos):
 output=Path(repos['study_output']);output.mkdir(parents=True,exist_ok=True)
 scans={}
 for n in ('common-cost58','common-cost52','common-lowmemory','common-loose-cost58','common-loose-cost52','common-loose-lowmemory','common-diagonal-cost58','common-diagonal-lowmemory','cross-cost58','cross-cost52','cross-lowmemory','cross-loose-cost58','cross-loose-lowmemory','cross-combined-final','cross-replacement-mode'):
  scans[n]=ints((P/(n+'.log')).read_text().splitlines()[0])
 assert scans['common-cost58']['saved']==scans['common-cost52']['saved']==24 and scans['cross-cost58']['saved']==scans['cross-cost52']['saved']==1
 assert all(z['saved']==0 for k,z in scans.items()if k.endswith('lowmemory'))
 locals={}
 for n in ('local-native-receipt.json','local-native-depth-receipt.json','cross-native-receipt.json'):
  z=json.loads((P/n).read_text());assert z['passed'];assert all(r['value_errors']==r['phase_errors']==0 for panel in z['panels']for r in panel['results']);locals[n]=dict(distinct_dirty_cases=z['distinct_dirty_cases'],actual_native_replays=z['actual_native_replays'])
 allrows=[]
 for name,splice,replay,depth,delta in (
 ('cost58-common','cost58-common-rank-receipt.json','cost58-full-common-receipt-4096.json','cost58-common-rank-reaction-depth.json',24),
 ('cost52-common','cost52-common-rank-receipt.json','cost52-full-common-receipt-4096.json','cost52-common-rank-reaction-depth.json',24),
 ('cost58-depth','cost58-common-rank-depth-receipt.json','cost58-full-common-depth-receipt-4096.json','cost58-common-rank-depth-reaction-depth.json',24),
 ('cost58-combined','cost58-common-rank-cross-receipt.json','cost58-full-common-cross-receipt-4096.json','cost58-common-rank-cross-reaction-depth.json',25),
 ('replacement-mode','replacement-mode-cross-receipt.json','replacement-mode-cross-replay-4096.json','replacement-mode-cross-depth.json',1)):
  r=json.loads((P/splice).read_text());v=json.loads((P/replay).read_text());d=json.loads((P/depth).read_text());assert r['passed']and v['passed']and r['all_other_columns_preserved']and r['byte_readback'];a,b=v['results'];assert a['sha256']==r['source_sha256']and b['sha256']==r['candidate_sha256']and a['static_T']-b['static_T']==delta and v['active_T_reduction']==4096*delta and v['actual_matched_shots']==4096;assert all(a[k]==b[k]for k in ('value_digest','mask_digest','ancilla_digest','phase_digest','error_indices'));assert all(x[k]==0 for x in (a,b)for k in ('value_errors','raw_phase_errors','mask_errors','ancilla_errors'));assert d['qubits']==r['width']==889 and d['instructions']==b['instructions']
  allrows.append(dict(name=name,width=889,source=r['source_sha256'],candidate=r['candidate_sha256'],static_T_before=a['static_T'],static_T_after=b['static_T'],active_T_total_before=a['active_T_total'],active_T_total_after=b['active_T_total'],matched_official_core_shots=4096,errors=0,all_output_digests_equal=True,instructions=b['instructions'],reaction_depth=d['reaction_depth'],splice_sha256=sha(P/splice),replay_sha256=sha(P/replay),depth_sha256=sha(P/depth)))
 files=['common_rank_scan.cpp','common_rank_loose.cpp','common_rank_diagonal.cpp','cross_control_scan.cpp','cross_control_loose.cpp','synth_common.py','cross_synth.py','patch_cross_only.py','native_windows.py','native_cross.py','full_common_replay.py','replay_patch.py','RANK-R3.md']+[n+'.log'for n in scans]
 out=dict(passed=True,scope='Actual native controlled-affine common-factor rank compression and asymmetric cross-control matrix-pencil sharing, arbitrary 37/73 dirty-state exact ANF, full matched official-core replays. 900Q rank scan no wins; no general tensor rank or leaderboard advantage claim.',sources=[dict(path=x,sha256=sha(P/x))for x in files],scans=scans,local_native=locals,native_candidates=allrows,selected_integrated_candidate=allrows[-1])
 (output/'rank-r3-study-result.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');return out
if __name__=='__main__':print(run_study({'study_output':str(P/'study')})['passed'])
