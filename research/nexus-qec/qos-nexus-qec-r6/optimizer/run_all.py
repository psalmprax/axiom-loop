"""One trusted fleet entrypoint; each adapter has its own persistent checkpoint and semantic scope."""
import argparse,concurrent.futures,hashlib,json,os,sqlite3,subprocess,sys,time
from pathlib import Path
D=Path(__file__).resolve().parent
TRACKS={
 'geometry':('../geometry/adapter.py',28,4),
 'decoder':('../decoder/adapter.py',12,3),
 'extraction':('../extraction/adapter.py',30,4),
 'certificate':('../certificate/optimizer_d41.py',12,3),
 'certificate-frontier':('../certificate/optimizer_adapter.py',16,3),
 'composition':('../composition/adapter.py',12,3),
 'joint':('../joint/adapter.py',20,4),
}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def run(track,spec,root,anchors):
 adapter,jobs,rounds=spec;work=root/track;work.mkdir(parents=True,exist_ok=True)
 before=None;p=work/'receipt.json'
 if p.exists():before=json.loads(p.read_bytes())
 cmd=[sys.executable,str(D/'engine.py'),str((D/adapter).resolve()),str(work),'--max-jobs',str(jobs),'--max-rounds',str(rounds)]
 if track in anchors:cmd+=['--anchor',anchors[track]]
 env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',MPLCONFIGDIR='/tmp/qec-r6-fleet-'+track)
 t=time.perf_counter_ns()
 res=subprocess.run(cmd,cwd=D,env=env,capture_output=True,text=True)
 (work/'fleet.log').write_text(res.stdout+res.stderr)
 if res.returncode!=0 or not p.exists():return {'track':track,'passed':False,'exit_code':res.returncode,'error':(res.stderr or res.stdout)[-2000:],'elapsed_ns':time.perf_counter_ns()-t}
 r=json.loads(p.read_bytes());db=sqlite3.connect(work/'checkpoint.sqlite')
 configs={cid:json.loads(c)for cid,c in db.execute('SELECT id,config FROM candidates')};db.close()
 # Semantic duplicate accounting across separately source-pinned certificate portfolios.
 keys=[];cs=set();det=set();emp=0;detcalls=0
 for j in r['jobs']:
  if j['state']!='complete':continue
  z=json.loads(j['result']);c=configs[j['id']]
  key=hashlib.sha256(canonical({'config':c,'scope':z['scope']})).hexdigest();cs.add(key)
  if z.get('deterministic_certificate') or 'risk_upper'in z:det.add(key);detcalls+=1
  else:emp+=1
  keys.append(hashlib.sha256(canonical({'semantic_key':key,'seed':j['seed']})).hexdigest())
 return {'track':track,'passed':r['passed'] and r['state']in('admitted','rollback_or_unchanged'),'state':r['state'],'receipt_sha256':sha(p),'checkpoint_sha256':r['checkpoint_sha256'],'identity':r['identity'],'incumbent_config':r['incumbent_config'],'incumbent_results':r['incumbent_results'],'candidate_ids':r['unique_candidates'],'completed_calls':r['actual_completed_evaluations'],'attempts':r['attempts'],'before_completed_calls':before['actual_completed_evaluations']if before else 0,'before_checkpoint_sha256':before['checkpoint_sha256']if before else None,'new_completed_calls':r['actual_completed_evaluations']-(before['actual_completed_evaluations']if before else 0),'refused_jobs':r['refused_jobs'],'finalization':r['finalization'],'last_frontier_configs':[configs[i]for i in json.loads(r['rounds'][-1]['frontier'])]if r['rounds'] and r['rounds'][-1]['frontier']else [],'semantic_config_keys':sorted(cs),'semantic_seed_keys':keys,'deterministic_exact_profile_keys':sorted(det),'empirical_calls':emp,'deterministic_revalidation_calls':detcalls,'anchor_supplied':track in anchors,'elapsed_ns':time.perf_counter_ns()-t}
def main():
 p=argparse.ArgumentParser();p.add_argument('--work-root',type=Path,default=D/'work');p.add_argument('--anchors',type=Path,help='externally retained checkpoint hashes by track; absent uses independent verifier replay');p.add_argument('--parallel',type=int,default=2);p.add_argument('--out',type=Path,default=None);a=p.parse_args()
 if not 1<=a.parallel<=3:raise ValueError('limit 1..3 concurrent workers')
 anchors=json.loads(a.anchors.read_bytes())if a.anchors else {}
 if type(anchors)is not dict or set(anchors)-set(TRACKS)or any(type(x)is not str or len(x)!=64 for x in anchors.values()):raise ValueError('anchor file schema')
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.parallel)as ex:
  rows=list(ex.map(lambda item:run(item[0],item[1],a.work_root,anchors),TRACKS.items()))
 good=[r for r in rows if 'semantic_config_keys'in r]
 cs={x for r in good for x in r['semantic_config_keys']};ss={x for r in good for x in r['semantic_seed_keys']};dc={x for r in good for x in r['deterministic_exact_profile_keys']}
 result={'passed':all(r['passed']for r in rows),'campaign':'R6 checkpointed optimizer fleet','scope':'one trusted dispatcher across separate contracts, plus actual joint geometry/native-extraction/posterior experiment. Anchor file is caller trust root; local captured anchors demonstrate exact same-run resume, not protection against attacker controlling both anchors and DB. Exact deterministic proof revalidations counted separately from unique profiles; same-seed matched empirical calls are not independent observations. No claim 10T physical executions.','source_sha256':sha(__file__),'engine_sha256':sha(D/'engine.py'),'tracks':rows,'total_completed_adapter_calls':sum(r['completed_calls']for r in good),'new_completed_adapter_calls':sum(r['new_completed_calls']for r in good),'total_candidate_ids':sum(r['candidate_ids']for r in good),'unique_semantic_completed_configs':len(cs),'unique_semantic_seed_pairs':len(ss),'empirical_evaluation_calls':sum(r['empirical_calls']for r in good),'deterministic_revalidation_calls':sum(r['deterministic_revalidation_calls']for r in good),'unique_deterministic_exact_profiles':len(dc),'partition_receipt_sha256':sha(D/'partition-receipt.json'),'shard_replay_sha256':sha(D/'shard-replay.json'),'resume_receipt_sha256':sha(D/'resume-receipt.json'),'regression_source_sha256':sha(D/'test_engine.py'),'anchors_sha256':sha(a.anchors)if a.anchors else None}
 a.out=a.out or a.work_root/'fleet-receipt.json'
 if a.out.resolve()==(D/'fleet-receipt.json').resolve():raise ValueError('reserved archive receipt')
 a.out.write_bytes(canonical(result));print(json.dumps({k:v for k,v in result.items()if k!='tracks'},sort_keys=True))
 if not result['passed']:sys.exit(1)
if __name__=='__main__':main()
