"""Independent read-only recursive optimizer checkpoint verifier.
External identity is trust anchor for adapter sources; optional external
snapshot anchor permits validating cached bytes without executing adapter.
Absent snapshot anchor, rerun trusted adapter verifier on all completed jobs.
"""
from pathlib import Path
import sys,json,hashlib,sqlite3,argparse,importlib.util
from fractions import Fraction
TABLES={'meta':'k','candidates':'id','jobs':'id,seed','rounds':'number','finalization':'id'}
SEEDS=(202701030701,202701030711)
HOLDOUT=(202701039901,)
def req(v,msg):
    if not v:raise ValueError(msg)
def exact(o):
    if type(o) in (str,int,bool,type(None)):return
    if type(o)is list:
        for x in o:exact(x)
    elif type(o)is dict:
        for k,v in o.items():req(type(k)is str,'key');exact(v)
    else:raise ValueError('nonexact JSON')
def canonical(o):exact(o);return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def digest(o):return hashlib.sha256(canonical(o)).hexdigest()
def filehash(p):
    h=hashlib.sha256()
    with Path(p).open('rb')as f:
        for a in iter(lambda:f.read(1024*1024),b''):h.update(a)
    return h.hexdigest()
def canonical_load(s):
    v=json.loads(s);req(s.encode()==canonical(v),'noncanonical JSON bytes');return v
def safe(base,relative):
    req(type(relative)is str and relative and not Path(relative).is_absolute() and '..'not in Path(relative).parts,'relative path')
    p=(base/relative).resolve();req(p.is_relative_to(base),'path escape');return p
def nat(v):req(type(v)is int and v>=0,'nonnegative int');return v
def sample(v):
    req(type(v)is dict and set(v)=={'fails','shots'},'sample shape')
    n,f=nat(v['shots']),nat(v['fails']);req(0<n and f<=n,'sample count');return n,f
def vector(r):
    req(type(r)is dict and type(r.get('scope'))is str and r['scope'],'scope')
    # Never allow simultaneous proof and empirical metrics. Physical scope
    # strings and optional exact contract carried in comparison structure.
    proof='risk_upper'in r;req(proof!=('empirical_error'in r),'distinct evidence kind')
    # Any explicit target-admission claim is disallowed in generic result;
    # mathematical bound is a scoped metric, not global hardware promise.
    for k in ('target_met','hardware_target_met','universal_superiority','guaranteed_hardware_error','error_promise','actual_literal_workers'):
      req(k not in r,'unjustified target claim in optimizer result')
    co=r.get('contract');exact(co);contract={'scope':r['scope'],'kind':'proof'if proof else 'empirical','contract':co}
    if proof:
        req(type(r['risk_upper'])is str and 'strata'not in r,'exact proof metric')
        q=Fraction(r['risk_upper']);req(0<=q<=1,'risk probability')
        metrics=[q]
    else:
        n,f=sample(r['empirical_error']);metrics=[Fraction(f)];contract['shots']=n
        strata=r.get('strata',{});req(type(strata)is dict,'strata');contract['strata']={}
        for k,v in sorted(strata.items()):
            n,f=sample(v);contract['strata'][k]=n;metrics.append(Fraction(f))
        # Strata can overlap or encode worst-lane counts; sum not assumed.
    rs=r.get('resources');req(type(rs)is dict and bool(rs),'resource dimensions')
    contract['resources']=sorted(rs)
    metrics.extend(Fraction(nat(v))for _,v in sorted(rs.items()))
    return contract,metrics
def compare(c,b):
    if len(c)!=len(b)or not c:return False,False
    v=[vector(x)for x in c];w=[vector(x)for x in b]
    if any(a[0]!=z[0]for a,z in zip(v,w)):return False,False
    pairs=[(u,z)for a,b in zip(v,w)for u,z in zip(a[1],b[1])]
    return (all(x<=y for x,y in pairs)and any(x<y for x,y in pairs)),True
def artifacts(r,out):
    a=r.get('artifacts');req(type(a)is dict and a,'artifact list')
    for k,h in a.items():
        p=safe(out,k);req(p.is_file()and type(h)is str and filehash(p)==h,'artifact bytes changed')
def adapter(path):
    spec=importlib.util.spec_from_file_location('r6_audit_adapter_'+filehash(path)[:16],path);m=importlib.util.module_from_spec(spec);sys.path.insert(0,str(path.parent));sys.modules[spec.name]=m
    try:spec.loader.exec_module(m)
    finally:sys.path.pop(0)
    return m
def verify(work,expected_identity,expected_checkpoint=None):
    work=Path(work).resolve();receipt=json.loads((work/'receipt.json').read_text())
    db=sqlite3.connect('file:'+str(work/'checkpoint.sqlite')+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    try:
        req(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','sqlite integrity')
        snapshot={t:[dict(x)for x in db.execute('SELECT * FROM '+t+' ORDER BY '+order)]for t,order in TABLES.items()}
    finally:db.close()
    h=digest(snapshot);req(h==receipt['checkpoint_sha256'],'snapshot receipt mismatch')
    if expected_checkpoint is not None:req(h==expected_checkpoint,'retained checkpoint anchor mismatch')
    met={x['k']:x['v']for x in snapshot['meta']};manifest=canonical_load(met['manifest'])
    req(digest(manifest)==met['identity']==expected_identity==receipt['identity']and manifest==receipt['source_manifest'],'external identity/source manifest')
    req(tuple(manifest['seeds'])==SEEDS and tuple(manifest['fresh_admission_seeds'])==HOLDOUT,'seed contract')
    for k,v in manifest['sources'].items():req(Path(k).is_file()and filehash(k)==v,'source changed')
    ap=Path(manifest['adapter']);req(str(ap)in manifest['sources'],'adapter unpinned')
    m=adapter(ap)
    cs={x['id']:x for x in snapshot['candidates']};req(len(cs)==len(snapshot['candidates']),'duplicate candidate')
    configs={}
    for i,x in cs.items():
        c=canonical_load(x['config']);req(type(c)is dict and digest({'identity':expected_identity,'config':c})==i,'candidate digest')
        if callable(getattr(m,'canonical_config',None)):req(m.canonical_config(c)==c,'candidate noncanonical')
        configs[i]=c
    finrows=snapshot['finalization'];req(len(finrows)<=1,'finalization singleton');fin=finrows[0]if finrows else None
    jobmap={i:{}for i in cs};states={i:{}for i in cs};actual=attempts=proof=emp=0
    for j in snapshot['jobs']:
      cid,seed=j['id'],j['seed'];req(cid in cs and seed in SEEDS+HOLDOUT and seed not in jobmap[cid],'job identity')
      state=j['state'];states[cid][seed]=state;req(state in ('pending','running','complete','refused'),'state');nat(j['attempt']);attempts+=j['attempt']
      if state=='complete':
        req(j['attempt']>0 and j['token']is None and j['error']is None,'stale job token/error')
        r=canonical_load(j['result']);req(digest(r)==j['result_sha'],'result digest')
        output=safe(work,j['output']);req(output.is_dir(),'output path')
        vector(r);artifacts(r,output)
        if expected_checkpoint is None:
          before=digest(r);req(m.verify(configs[cid],seed,r,output)is True,'adapter independent verification refused');req(digest(r)==before,'adapter mutated result');artifacts(r,output)
        actual+=1
        if 'risk_upper'in r:proof+=1
        else:emp+=1
        jobmap[cid][seed]=r
      else:
        req(j['result']is None and j['result_sha']is None,'incomplete job with result')
        jobmap[cid][seed]=None
    for cid,x in jobmap.items():
        expected=SEEDS+HOLDOUT if fin and fin['provisional']!=fin['baseline'] and cid in (fin['provisional'],fin['baseline'])else SEEDS
        req(tuple(sorted(x))==expected,'seed panel incomplete or leaked holdout')
    def results(i,seeds=SEEDS):
        a=[jobmap[i].get(s)for s in seeds];return a if all(v is not None for v in a)else None
    def refused(i,seeds=SEEDS):return any(states[i].get(s)=='refused'for s in seeds)
    b=met['baseline'];req(b in cs and cs[b]['first_round']==-1 and receipt['baseline']==b,'baseline')
    base=m.baseline_config()if callable(getattr(m,'baseline_config',None))else m.generate(0,None)[0]
    if callable(getattr(m,'canonical_config',None)):base=m.canonical_config(base)
    req(base==configs[b],'baseline changed')
    inc=b;active=False;completed_rounds=0
    for i,row in enumerate(snapshot['rounds']):
      req(not active and row['number']==i and row['incumbent']==inc,'round chain')
      ids=canonical_load(row['proposals']);req(type(ids)is list and len(ids)==len(set(ids)) and all(x in cs for x in ids),'duplicate or unknown proposals')
      expected=set()
      for c in m.generate(i,configs[inc]):
        if callable(getattr(m,'canonical_config',None)):c=m.canonical_config(c)
        expected.add(digest({'identity':expected_identity,'config':c}))
      req(set(ids)==expected,'generator result mismatch')
      if row['status']=='active':
        active=True;req(row['selected']is None and row['frontier']is None,'active selection')
      elif row['status']=='complete':
        base=results(inc);req(base and all(results(x)or refused(x)for x in ids),'unverified candidate')
        # Cumulative front for completed historical plus this round candidates;
        # use current implementation convention if source explicitly local.
        allids=[cid for cid,c in cs.items()if c['first_round']<=i and results(cid)]
        valid=[x for x in sorted(set(allids))if compare(results(x),base)[1]]
        front=[x for x in valid if not any(j!=x and compare(results(j),results(x))[0]for j in valid)]
        winners=[x for x in front if compare(results(x),base)[0]]
        sel=min(winners,default=inc)
        req(sel==row['selected'] and front==canonical_load(row['frontier']),'Pareto promotion/frontier mismatch')
        inc=sel;completed_rounds+=1
      else:raise ValueError('round status')
    if fin:
      req(not active and fin['id']==1 and fin['provisional']==inc and fin['baseline']==b,'fresh admission lineage')
      if fin['status']=='complete':
        winner=b
        if inc!=b:
          baseline_fresh=results(b,HOLDOUT);cand_fresh=results(inc,HOLDOUT)
          req(baseline_fresh,'fresh baseline missing')
          req(cand_fresh or refused(inc,HOLDOUT),'fresh candidate incomplete')
          if cand_fresh and compare(cand_fresh,baseline_fresh)[0]:winner=inc
        req(fin['selected']==winner,'fresh selection mismatch');inc=winner
      elif fin['status']=='active':
        req(fin['selected']is None,'fresh active selected');inc=b
      else:raise ValueError('fresh status')
    req(receipt['finalization']==finrows and tuple(receipt['fresh_panel_seeds'])==HOLDOUT,'fresh receipt')
    req(receipt['incumbent']==inc and receipt['incumbent_config']==configs[inc]and receipt['incumbent_results']==results(inc),'incumbent receipt')
    req(receipt['actual_completed_evaluations']==actual and receipt['attempts']==attempts and receipt['unique_candidates']==len(cs) and receipt['refused_jobs']==sum(x['state']=='refused'for x in snapshot['jobs']),'receipt count')
    req(receipt['jobs']==snapshot['jobs']and receipt['rounds']==snapshot['rounds'],'receipt rows')
    req(receipt['state']in ('budget','plateau','refused','admitted','rollback_or_unchanged','fresh_budget','fresh_refused') and receipt['passed']==(receipt['state']not in ('refused','fresh_refused')),'receipt state')
    return dict(passed=True,identity=expected_identity,checkpoint_sha256=h,actual_completed_evaluations=actual,proof_metric_evaluations=proof,empirical_metric_evaluations=emp,unique_candidates=len(cs),completed_rounds=completed_rounds,retained_anchor=expected_checkpoint is not None,incumbent=inc,scope='source-bound checkpoint/result integrity and conservative seed-matched Pareto only; no global or cross-contract hardware error promise')
def main():
 p=argparse.ArgumentParser();p.add_argument('work');p.add_argument('--identity',required=True);p.add_argument('--checkpoint');p.add_argument('--out',type=Path);a=p.parse_args()
 out=verify(a.work,a.identity,a.checkpoint)
 if a.out:a.out.write_text(json.dumps(out,indent=2))
 print(json.dumps(out,indent=2))
if __name__=='__main__':main()
