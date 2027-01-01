"""Independent actual completed fleet accounting and semantic dedup."""
from pathlib import Path
import json,sqlite3
from verdict import req,filehash,digest
HERE=Path(__file__).parent;ROOT=HERE.parents[1];D=ROOT/'qos-nexus-qec-r6/optimizer'
def main():
 p=D/'fleet-receipt.json';r=json.loads(p.read_bytes())
 for k,name in [('source_sha256','run_all.py'),('engine_sha256','engine.py'),('partition_receipt_sha256','partition-receipt.json'),('shard_replay_sha256','shard-replay.json'),('resume_receipt_sha256','resume-receipt.json'),('test_log_sha256','tests.log'),('anchors_sha256','fleet-anchors.json')]:
    req(r[k]==filehash(D/name),'source pin '+name)
 anchors=json.loads((D/'fleet-anchors.json').read_text());tracks=[]
 config_union=set();seed_union=set();proof_union=set();total=ids=emp=det=new=0
 for t in r['tracks']:
    name=t['track'];w=D/'work'/name;f=w/'receipt.json';a=json.loads(f.read_bytes());z=json.loads((HERE/f'verdict-{name}.json').read_text())
    req(t['receipt_sha256']==filehash(f) and t['checkpoint_sha256']==a['checkpoint_sha256']==z['checkpoint_sha256']==anchors[name],'actual frozen checkpoint')
    req(a['identity']==t['identity']==z['identity'] and a['state']in('admitted','rollback_or_unchanged')and t['passed'],'state')
    req(a['incumbent_config']==t['incumbent_config'] and a['incumbent_results']==t['incumbent_results']and a['finalization']==t['finalization'],'selected rows')
    db=sqlite3.connect('file:'+str(w/'checkpoint.sqlite')+'?mode=ro',uri=True)
    try:config={i:json.loads(c)for i,c in db.execute('SELECT id,config FROM candidates')}
    finally:db.close()
    keys=[];cs=set();ps=set();e=d0=0
    for j in a['jobs']:
      if j['state']!='complete':continue
      q=json.loads(j['result']);key=digest(dict(config=config[j['id']],scope=q['scope']));cs.add(key)
      keys.append(digest(dict(semantic_key=key,seed=j['seed'])))
      if 'risk_upper'in q or q.get('deterministic_certificate'):d0+=1;ps.add(key)
      else:e+=1
    req(sorted(cs)==t['semantic_config_keys']and keys==t['semantic_seed_keys']and sorted(ps)==t['deterministic_exact_profile_keys'],'dedup accounting')
    req(len(keys)==a['actual_completed_evaluations']==t['completed_calls']==z['actual_completed_evaluations'],'completion counts')
    req(a['unique_candidates']==len(config)==t['candidate_ids']and a['attempts']==t['attempts'],'candidate/attempt counts')
    req(e==t['empirical_calls']and d0==t['deterministic_revalidation_calls'],'evidence kind counts')
    req(t['before_checkpoint_sha256']==a['checkpoint_sha256'] and t['new_completed_calls']==0 and t['before_completed_calls']==len(keys),'resume duplicate')
    config_union|=cs;seed_union.update(keys);proof_union|=ps;total+=len(keys);ids+=len(config);emp+=e;det+=d0;new+=t['new_completed_calls']
    tracks.append(dict(track=name,checkpoint_sha256=a['checkpoint_sha256'],completed_calls=len(keys),candidate_ids=len(config),state=a['state'],new_completed_calls=0,receipt_sha256=filehash(f)))
 out=dict(passed=True,producer_receipt_sha256=filehash(p),tracks=tracks,total_completed_adapter_calls=total,total_candidate_ids=ids,new_completed_adapter_calls=new,unique_semantic_completed_configs=len(config_union),unique_semantic_seed_pairs=len(seed_union),empirical_evaluation_calls=emp,deterministic_revalidation_calls=det,unique_deterministic_exact_profiles=len(proof_union),scope='Actual completed calls from seven independent contract checkpoints, semantic dedup across overlapping direct certificate portfolios. All anchor same-run resumption snapshots exact, new calls0. Deterministic proof receipt revalidation is not new native proof run, empirical same-seed calls not independent hardware shots; no global risk guarantee or autonomous source migration.')
 for k in ('total_completed_adapter_calls','total_candidate_ids','new_completed_adapter_calls','unique_semantic_completed_configs','unique_semantic_seed_pairs','empirical_evaluation_calls','deterministic_revalidation_calls','unique_deterministic_exact_profiles'):req(r[k]==out[k],'aggregate '+k)
 (HERE/'fleet-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
