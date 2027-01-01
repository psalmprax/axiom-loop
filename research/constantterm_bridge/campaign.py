"""Six mutually exclusive bounded implementation tracks for 29 external headlines.
External reference proof verification is distinguished from our local scope.
No benchmark or general theorem promotion is possible in this campaign.
"""
from __future__ import annotations
import argparse,concurrent.futures,contextlib,hashlib,importlib,json,os,subprocess,sys,time
from pathlib import Path
from . import registry as reg
from axiom_loop.nexus.ledger import Ledger,canonical_json
from axiom_loop.nexus.admission_r5 import audited_snapshot
from axiom_loop.nexus.admission_r6 import EvidenceIndex,verify as verify_merkle,enc

ROOT=Path(__file__).resolve().parents[2]
OWNER_IDS={name:i+1 for i,name in enumerate(reg.GROUPS)}


def fsha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def manifest_files(path):
    result={};total=0
    for p in sorted(path.rglob('*')):
        if p.is_symlink():raise ValueError('artifact symlink refused')
        if p.is_file():
            total+=p.stat().st_size
            if len(result)>=1000 or total>100_000_000:raise ValueError('artifact budget exceeded')
            result[p.relative_to(path).as_posix()]=fsha(p)
    return result

def _contains(v,target):
    if isinstance(v,dict):return any(_contains(x,target)for x in v.values())
    if isinstance(v,list):return any(_contains(x,target)for x in v)
    return v==target

def validate_owner(owner,result,registry):
    if owner not in reg.GROUPS or result.get('passed') is not True or not isinstance(result.get('scope'),str):raise ValueError('worker validity')
    canonical_json(result) # fail closed for inexact float/unsafe unsupported objects
    if result.get('full_general_theorems_proved',0)!=0:raise ValueError('unsupported general proof count')
    if not _contains(result,reg.CHALLENGE_SHA):raise ValueError('challenge hash missing in worker receipt')
    rows=result.get('theorems');expected={'Results.'+x for x in reg.GROUPS[owner]}
    if not isinstance(rows,dict)or set(rows)!=expected:raise ValueError('worker theorem ownership mismatch')
    index={r['name']:r for r in registry['headlines']};normalized={}
    for key,v in rows.items():
        if not isinstance(v,dict):raise ValueError('invalid theorem row')
        for field in ('full_general_proof','general_proof','full_general','proved_general','general_theorem_proved','full_theorem_proved'):
            if field in v and v[field] is not False:raise ValueError('unverified full theorem promotion')
        status=v.get('status')or v.get('implementation_status')
        if not isinstance(status,str) or not (any(t in status.casefold() for t in ('bounded','partial','scoped','unresolved','not_proved')) or (index[key]['alias_dependencies'] and any(t in status.casefold() for t in ('conjunction','alias')))):raise ValueError('unscoped theorem status')
        scope=v.get('bounded_scope')or v.get('scope')or (v.get('evidence',{}).get('scope')if isinstance(v.get('evidence'),dict)else None)or v.get('implemented')or v.get('implemented_diagnostics')or v.get('bounded_parts')or v.get('clause_coverage')
        missing=v.get('full_general_missing')or v.get('missing')or v.get('clause_coverage')or v.get('limitations')or v.get('unresolved')or v.get('not_proved')or v.get('missing_full_general_proof')
        if not scope or not missing:raise ValueError('missing bounded scope or unresolved boundary: '+key)
        for field in ('declaration_sha256','statement_sha256','source_declaration_sha256'):
            if field in v and v[field] not in (index[key]['statement_sha256'],index[key]['statement_with_eol_sha256']):raise ValueError('headline source comparison failed: '+key)
        normalized[key]={'owner':owner,'status':'bounded_implementation_verified','full_general_proof':False,'classical_semantic_equivalence_verified':False,
                         'bounded_scope':scope,'missing_full_general':missing,'statement_sha256':index[key]['statement_sha256'],'source_line':index[key]['line'],'alias_dependencies':index[key]['alias_dependencies']}
    return normalized

def dependency_matrix(registry,groups):
    allrows={}
    for name in reg.GROUPS:
        for k,r in validate_owner(name,groups[name],registry).items():
            if k in allrows:raise ValueError('overlapping headline coverage')
            allrows[k]=r
    expected={x['name']for x in registry['headlines']}
    if set(allrows)!=expected:raise ValueError('missing headline coverage')
    for name,row in allrows.items():
        row['alias_dependencies_bounded_implemented']=all(x in allrows for x in row['alias_dependencies'])
        row['alias_dependencies_full_general']=bool(row['alias_dependencies'])and all(allrows[x]['full_general_proof']for x in row['alias_dependencies'])
    return allrows

def worker(owner,repos):
    with contextlib.redirect_stdout(sys.stderr):
        module=importlib.import_module('.'+owner,package=__package__);result=module.run_study(repos)
        checker=getattr(module,'verify_study_result',None)
        if checker:
            review=checker(result,repos)
            if review is not True and not (isinstance(review,dict) and review.get('passed') is True):raise ValueError('independent certificate replay refused')
            result={**result,'independent_replay':review}
    sys.stdout.write(canonical_json(result))

def run(challenge,comparator,out,*,stage_root,reference_root=None,workers=6,timeout=900):
    if not 1<=workers<=6 or not 1<=timeout<=900:raise ValueError('execution bound')
    challenge=Path(challenge).resolve(strict=True);comparator=Path(comparator).resolve(strict=True);out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    registry=reg.index(challenge,comparator);(out/'headlines.json').write_bytes(reg.canon(registry));part=reg.partition_study(registry);(out/'partition.json').write_bytes(reg.canon(part))
    src=Path(__file__).parent
    implementation={p.name:fsha(p)for p in sorted(src.iterdir())if p.is_file()and p.suffix in ('.py','.lean','.json','.gz')}
    base='91fe28bb09c20a22acb2413d4f656a30fd34bdf4'
    stage_root=Path(stage_root).resolve(strict=True)
    if subprocess.check_output(['git','-C',str(stage_root),'rev-parse','HEAD'],text=True).strip()!=base or subprocess.check_output(['git','-C',str(stage_root),'status','--porcelain'],text=True).strip():raise ValueError('pinned stage checkout absent or dirty')
    reference_root=Path(reference_root or ROOT).resolve(strict=True)
    reference='61d2d10b2c331b28e37e60c6e8dad9d0267f7c86'
    if subprocess.check_output(['git','-C',str(reference_root),'rev-parse','HEAD'],text=True).strip()!=reference:raise ValueError('pinned R6 reference absent')
    manifest={'schema':'constantterm-six-workstreams/1','source_commit':reg.COMMIT,'challenge_sha256':reg.CHALLENGE_SHA,'comparator_sha256':reg.COMPARATOR_SHA,'baseline':base,'reference':reference,'registry_sha256':reg.sha(reg.canon(registry)),'implementation':implementation,'owners':{k:list(v)for k,v in reg.GROUPS.items()},'alias_dependencies':{k:list(v)for k,v in reg.ALIAS.items()},'scope':'bounded implementations only; no new general proof claims','workers':workers}
    raw=reg.canon(manifest);msha=hashlib.sha256(raw).hexdigest();(out/'manifest.json').write_bytes(raw)
    db=out/'ledger.sqlite'
    if db.exists():raise ValueError('choose a fresh output directory to avoid mixing actual runs')
    with Ledger(db,budget=14)as l:
        for name,i in OWNER_IDS.items():l.register_unit(i,{'owner':name,'manifest':msha,'theorems':list(reg.GROUPS[name])},1,exclusion_key=name)
        l.register_unit(7,{'owner':'coordinator','manifest':msha,'theorems':29},1)
    repos={'loop':str(stage_root),'challenge':str(challenge),'comparator':str(comparator)}
    def one(name):
        uid=OWNER_IDS[name];actor='constantterm-worker:'+name;artifact=out/'study-artifacts'/name;artifact.mkdir(parents=True,exist_ok=True)
        with Ledger(db)as l:
            fence=l.claim(uid,actor,(timeout+90)*1000)['fence'];l.charge(uid,actor,fence,'execution',1)
            env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1')
            start=time.monotonic_ns()
            proc=subprocess.run([sys.executable,'-m','research.constantterm_bridge.campaign','--worker',name,'--repos-json',json.dumps({**repos,'loop':str(reference_root if name=='analytic' else stage_root),'study_output':str(artifact)})],cwd=ROOT,env=env,capture_output=True,timeout=timeout)
            (out/(name+'.log')).write_bytes(proc.stderr)
            if proc.returncode:raise ValueError('worker raised: '+proc.stderr.decode(errors='replace')[-2500:])
            if len(proc.stdout)>20_000_000:raise ValueError('result size cap')
            result=json.loads(proc.stdout);normalized=validate_owner(name,result,registry)
            row={'unit_id':uid,'owner':name,'elapsed_ms':(time.monotonic_ns()-start)//1_000_000,'result':result,'normalized':normalized,'artifact_outputs':manifest_files(artifact)}
            eid=l.finish(uid,actor,fence,row);l.verify_evidence(eid,'constantterm-coordinator','pass',{'ownership':sorted(normalized),'source_manifest':msha,'general_proofs':0});outpath=out/(name+'-receipt.json');outpath.write_bytes(reg.canon({**row,'evidence_id':eid}));return row,eid
    results={};ids={};failed={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers)as pool:
        fs={pool.submit(one,name):name for name in reg.GROUPS}
        for fut in concurrent.futures.as_completed(fs):
            name=fs[fut]
            try:r,e=fut.result();results[name]=r;ids[name]=e;print(name,'pass',flush=True)
            except Exception as exc:failed[name]=str(exc);print(name,'failed',str(exc)[-500:],flush=True)
    if failed:
        (out/'failures.json').write_bytes(reg.canon(failed));raise ValueError('incomplete worker campaign: '+str(failed))
    matrix=dependency_matrix(registry,{n:r['result']for n,r in results.items()})
    with Ledger(db)as l:
        snap=audited_snapshot(db,l.tip());assert all(snap['accepted'][eid]for eid in ids.values())
        for name,r in results.items():
            if manifest_files(out/'study-artifacts'/name)!=r['artifact_outputs']:raise ValueError('changed worker artifact')
        actor='constantterm-coordinator-matrix';f=l.claim(7,actor,60000)['fence'];l.charge(7,actor,f,'dependency-closure',1)
        matrix_row={'full_headline_count':29,'bounded_headline_count':29,'full_general_proofs':0,'classical_semantic_equivalence_verified':0,'matrix':matrix,'alias_cross_workstream':True}
        eid=l.finish(7,actor,f,matrix_row,sources=sorted(ids.values()));l.verify_evidence(eid,'constantterm-registry-independent','pass',{'exact_unique_headlines':29,'all_general_flags_false':True,'alias_edges':sum(len(v)for v in reg.ALIAS.values())});tip=l.tip();audit=l.audit(anchor=tip)
    report={'passed':True,'headlines':29,'bounded_implemented':29,'full_general_proofs':0,'classical_semantic_equivalence_verified':0,'owner_tracks':6,'alias_conjunctions':5,'auxiliary_comparator_obligations_inventoried':3829,'source_manifest_sha256':msha,'ledger_tip':tip,'ledger_audit':audit,'owner_evidence_ids':ids,'combined_evidence_id':eid,'partition':part,'matrix':matrix,'scope':'New bounded executable cases mapped to all 29 headlines. External formal proof check is not locally rerun and does not establish semantic correspondence.'}
    data=reg.canon(report);(out/'report.json').write_bytes(data)
    idx=EvidenceIndex.from_ledger(db,tip,msha,hashlib.sha256(data).hexdigest());proof=idx.prove([eid]);assert verify_merkle(proof,idx.commitment,[eid])['targets'][eid];(out/'evidence-index-commitment.json').write_bytes(enc(idx.commitment));(out/'combined-multiproof.json').write_bytes(enc(proof));return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--challenge',type=Path);p.add_argument('--comparator',type=Path);p.add_argument('--out',type=Path);p.add_argument('--stage-root',type=Path);p.add_argument('--reference-root',type=Path);p.add_argument('--workers',type=int,default=6);p.add_argument('--worker');p.add_argument('--repos-json');p.add_argument('--timeout',type=int,default=900);a=p.parse_args()
 if a.worker:worker(a.worker,json.loads(a.repos_json))
 else:
  r=run(a.challenge,a.comparator,a.out,stage_root=a.stage_root,reference_root=a.reference_root,workers=a.workers,timeout=a.timeout);print(json.dumps({k:r[k]for k in ('passed','bounded_implemented','full_general_proofs','ledger_tip')},sort_keys=True))
