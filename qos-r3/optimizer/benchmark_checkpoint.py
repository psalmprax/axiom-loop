"""Actual frozen 100K R2 source/selected incumbents, exact adoption + resumed refeed."""
import argparse,gzip,json,time
from pathlib import Path
from checkpoint_optimizer import adopt,run,verify_selection,engine_identity
from semantic_proof import canonical,digest,metric
D=Path(__file__).parent
P=argparse.ArgumentParser();P.add_argument('tag',choices=['primary','heldout']);P.add_argument('--out',type=Path,default=D/'output');a=P.parse_args();a.out.mkdir(exist_ok=True,parents=True)
r1=D.parent.parent/'qos100k'/'compiler'/'output';r2=D.parent.parent/'qos-r2'/'compiler'/'output';tag=a.tag
def load(p):
 with gzip.open(p,'rb')as f:return json.load(f)
source=load(r1/f'{tag}-source.json.gz');old=load(r2/f'{tag}-v3-optimized.json.gz');parent=json.loads((r2/f'{tag}-v3-receipt.json').read_text());db=a.out/f'{tag}-journal.sqlite'
assert digest(source)==parent['source_sha256'] and digest(old)==parent['v3_sha256'];t=time.perf_counter_ns()
ad=adopt(source,old,parent,db);adt=time.perf_counter_ns()-t
t=time.perf_counter_ns();first=run(source,db,max_new_passes=1);pt=time.perf_counter_ns()-t
assert first['receipt']['state']in ('paused','converged') and first['receipt']['records'][0]['output_sha256']==digest(old)
t=time.perf_counter_ns();last=run(source,db);rt=time.perf_counter_ns()-t
assert last['receipt']['state']=='converged'and last['receipt']['records'][:first['receipt']['cursor']]==first['receipt']['records']
t=time.perf_counter_ns();assert verify_selection(source,last['circuit'],last['receipt'],db_path=db);vt=time.perf_counter_ns()-t
assert metric(last['circuit'])['gates']<=metric(old)['gates'] and metric(last['circuit'])['toffoli_like']<=metric(old)['toffoli_like']
# Reopen fully converged DB: no new attempted passes or changed chain.
again=run(source,db);assert again['receipt']==last['receipt'] and again['circuit']==last['circuit']
out={'passed':True,'tag':tag,'qubits':source['qubits'],'source_sha256':digest(source),'prior_r2_sha256':digest(old),'new_best_sha256':digest(last['circuit']),'source_metric':metric(source),'prior_r2_metric':metric(old),'new_best_metric':metric(last['circuit']),'adopted':ad['adopted'],'adoption_time_ns':adt,'first_resume_time_ns':pt,'final_resume_time_ns':rt,'full_verification_time_ns':vt,'pause_cursor':first['receipt']['cursor'],'final_cursor':last['receipt']['cursor'],'accepted':last['receipt']['accepted'],'rejected':last['receipt']['rejected'],'engine_identity':engine_identity(),'source_measure_order_preserved':source['measure']==last['circuit']['measure'],'receipt':last['receipt']}
(a.out/f'{tag}-checkpoint-result.json').write_bytes(canonical(out));print(json.dumps({k:v for k,v in out.items()if k!='receipt'},indent=2),flush=True)
