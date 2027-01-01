"""Actual frozen 100K R3 original-source journals, cold and trusted warm."""
import argparse,gzip,json,time,shutil,statistics
from pathlib import Path
from incremental_proof import certify,digest,canonical
from checkpoint_reopen import issue_anchor,reopen,sealed_sha
from checkpoint_optimizer import run
D=Path(__file__).parent
P=argparse.ArgumentParser();P.add_argument('tag',choices=['primary','heldout']);P.add_argument('--out',type=Path,default=D/'output');a=P.parse_args();tag=a.tag;a.out.mkdir(exist_ok=True,parents=True)
base=D.parent.parent
def load(p):
 with gzip.open(p,'rb')as f:return json.load(f)
source=load(base/'qos100k'/'compiler'/'output'/f'{tag}-source.json.gz');candidate=load(base/'qos-r2'/'compiler'/'output'/f'{tag}-v3-optimized.json.gz')
prior=json.loads((base/'qos-r3'/'optimizer'/'output'/f'{tag}-checkpoint-result.json').read_bytes());receipt=prior['receipt']
original=base/'qos-r3'/'optimizer'/'output'/f'{tag}-journal.sqlite'
work=D/'work';work.mkdir(exist_ok=True);db=work/f'{tag}-sealed.sqlite';shutil.copyfile(original,db);assert sealed_sha(original)==sealed_sha(db)
def timed(f):
 t=time.perf_counter_ns();x=f();return x,time.perf_counter_ns()-t
cold,ct=timed(lambda:certify(source,candidate));pin=digest(cold);print(tag,'cold component',ct,cold['counts'],flush=True)
warm,wt=timed(lambda:certify(source,candidate,prior_certificate=cold,trusted_prior_sha256=pin));assert warm['new_anf_work']==0 and warm['counts']['trusted_reused_regions']==cold['counts']['fresh_anf_regions']+cold['counts']['same_run_reused_regions']-warm['counts']['same_run_reused_regions']
bound,at=timed(lambda:issue_anchor(source,candidate,receipt,db,certificate=cold,trusted_certificate_sha256=pin));print(tag,'anchor issued',at,flush=True)
assert bound['certificate']==cold;anchor=bound['anchor'];anchor_pin=bound['anchor_sha256']
# Matched same-input in-memory comparison; R3 reopen repeats original→best
# ANF (no transforms), R4 warm verifies sealed bytes and external pins.
r3=[];r4=[];observed=[]
for i in range(2):
 for mode in (('r3','r4')if i==0 else('r4','r3')):
  if mode=='r3':
   x,t=timed(lambda:run(source,db,max_new_passes=0));assert x['receipt']==receipt and x['circuit']==candidate;r3.append(t)
  else:
   x,t=timed(lambda:reopen(source,candidate,receipt,db,anchor=anchor,trusted_anchor_sha256=anchor_pin));assert x['mode']=='warm_external_anchor'and x['new_anf_work']==0;r4.append(t);observed.append(x)
assert observed[0]==observed[1] and sealed_sha(original)==sealed_sha(db)
for label,x in [('component-cold',cold),('component-warm',warm),('anchor',anchor),('reopen-receipt',observed[0])]:
 (a.out/f'{tag}-{label}.json').write_bytes(canonical(x))
rec={'passed':True,'tag':tag,'qubits':source['qubits'],'source_sha256':digest(source),'candidate_sha256':digest(candidate),'checkpoint_sha256':sealed_sha(db)[0],'chain_head':receipt['chain_head'],'prior_cursor':receipt['cursor'],'cold_component_ns':ct,'warm_component_ns':wt,'cold_counts':cold['counts'],'warm_counts':warm['counts'],'cold_fresh_anf_work':cold['new_anf_work'],'warm_fresh_anf_work':warm['new_anf_work'],'anchor_issue_ns':at,'trusted_anchor_sha256':anchor_pin,'cold_certificate_sha256':pin,'warm_certificate_sha256':digest(warm),'r3_full_reopen_ns':r3,'r4_warm_reopen_ns':r4,'r3_median_ns':int(statistics.median(r3)),'r4_median_ns':int(statistics.median(r4)),'new_optimizer_attempts_each':0,'r3_original_to_best_anf_recomputed':True,'r4_original_to_best_anf_recomputed':False,'scope':'same actual sealed original-source R3 journals, pinned original and admitted incumbent; R3 full run(max_new_passes=0) compared in alternating sequence to external anchored R4 reopen; cold anchor issue separate; measured host wall time includes byte/hash validation, no optimizer or native replay; trust is externally anchored prior verification not new proof'}
(a.out/f'{tag}-benchmark.json').write_bytes(canonical(rec));print(json.dumps(rec,indent=2),flush=True)
