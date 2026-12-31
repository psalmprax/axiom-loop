"""Rebind a finished journal to current engine identity without pass replay."""
import argparse,gzip,json,time
from pathlib import Path
from checkpoint_optimizer import run,verify_selection,engine_identity
from semantic_proof import canonical
D=Path(__file__).parent
P=argparse.ArgumentParser();P.add_argument('tag',choices=['primary','heldout']);a=P.parse_args();tag=a.tag
p=D/'output'/f'{tag}-checkpoint-result.json';r=json.loads(p.read_bytes());db=D/'output'/f'{tag}-journal.sqlite'
with gzip.open(D.parent.parent/'qos100k'/'compiler'/'output'/f'{tag}-source.json.gz','rb')as f:source=json.load(f)
t=time.perf_counter_ns();new=run(source,db,max_new_passes=0);resume=time.perf_counter_ns()-t
assert new['receipt']['records']==r['receipt']['records'] and new['receipt']['chain_head']==r['receipt']['chain_head'] and new['receipt']['state']=='converged'
t=time.perf_counter_ns();assert verify_selection(source,new['circuit'],new['receipt'],db_path=db);proof=time.perf_counter_ns()-t
r['receipt']=new['receipt'];r['engine_identity']=engine_identity();r['final_engine_reopen_time_ns']=resume;r['final_engine_verification_time_ns']=proof;r['new_attempts_on_refresh']=0;p.write_bytes(canonical(r));print(json.dumps({k:v for k,v in r.items()if k!='receipt'},indent=2),flush=True)
