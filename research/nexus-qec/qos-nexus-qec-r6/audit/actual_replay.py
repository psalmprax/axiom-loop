"""Fresh admitted geometry replay and isolated anchored CLI resumption."""
from geometry_check import *
from verdict import verify
import shutil,subprocess
def main():
 d=ROOT/'qos-nexus-qec-r6/optimizer/work/geometry';p=d/'receipt.json';r=json.loads(p.read_bytes())
 req(r['state']=='admitted' and r['finalization'][0]['selected']==r['incumbent'],'fresh admission')
 jobs=[j for j in r['jobs']if j['seed']==202701039901];req(len(jobs)==2 and {j['id']for j in jobs}=={r['baseline'],r['incumbent']},'fresh untouched pair')
 out=[]
 for j in jobs:
    x=json.loads(j['result']);f=d/j['output']/'geometry-evidence.json'
    req(sha(f)==x['artifacts']['geometry-evidence.json'],'actual artifact')
    a=verify_row(x);a.update(candidate_id=j['id'],seed=j['seed'],artifact_sha256=sha(f),admitted=j['id']==r['incumbent']);out.append(a)
 dest=HERE/'resume-work'
 if dest.exists():shutil.rmtree(dest)
 shutil.copytree(d,dest)
 before=verify(dest,r['identity'],r['checkpoint_sha256'])
 engine=ROOT/'qos-nexus-qec-r6/optimizer/engine.py';ad=Path(r['source_manifest']['adapter'])
 p1=subprocess.run([sys.executable,str(engine),str(ad),str(dest),'--max-jobs',str(r['max_jobs']),'--max-rounds',str(r['max_rounds']),'--anchor',r['checkpoint_sha256']],text=True,capture_output=True)
 req(p1.returncode==0,'resume CLI '+p1.stderr[:1000])
 q=json.loads((dest/'receipt.json').read_text());req(q['checkpoint_sha256']==r['checkpoint_sha256'] and q['actual_completed_evaluations']==r['actual_completed_evaluations'] and q['attempts']==r['attempts'] and q['incumbent']==r['incumbent'],'duplicate work/change on anchored resume')
 after=verify(dest,r['identity'],r['checkpoint_sha256'])
 result=dict(passed=True,actual_checkpoint_receipt_sha256=sha(p),retained_anchor=r['checkpoint_sha256'],fresh_replay=out,actual_fresh_physical_block_samples=sum(z['actual_samples_replayed']for z in out),isolated_cli_resume_exit_code=p1.returncode,prior_completed_evaluations=before['actual_completed_evaluations'],resumed_completed_evaluations=after['actual_completed_evaluations'],prior_attempts=r['attempts'],resumed_attempts=q['attempts'],checkpoint_unchanged=True,scope='Actual fresh holdout baseline and admitted twisted periodic candidate independently reconstructed and same-seed software replayed, raw hashes verified. Isolated copy of frozen checkpoint resumed with retained digest; no duplicate evaluation. No new hardware or ultra-rare target claim.')
 (HERE/'actual-resume-independent.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
 shutil.rmtree(dest)
if __name__=='__main__':main()
