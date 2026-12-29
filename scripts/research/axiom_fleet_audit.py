"""Cross-repository proof-gated convergence receipt supervisor.

Each repository retains its own scientific verifier and objective. This
supervisor does not adjudicate proofs or statistical validity itself; it
checks that the cited immutable artifacts, metric comparisons, controls, and
plateau/retention receipts agree. The optional runner executes explicit
repository-local commands in parallel, never a shell or Git publication.
"""
from __future__ import annotations
import argparse, concurrent.futures, gzip, hashlib, json, os, re, subprocess, sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

class AuditError(ValueError): pass

def need(ok,msg):
    if not ok: raise AuditError(msg)

def file_sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def under(root,relative):
    p=Path(relative)
    need(not p.is_absolute() and '..' not in p.parts,'relative artifact required')
    q=(root/p).resolve()
    need(q.is_relative_to(root.resolve()) and q.is_file(),'artifact outside bundle or missing')
    return q

def json_exact(p):
    def invalid(x):raise AuditError(f'nonfinite JSON value: {x}')
    return json.loads(gzip.open(p,'rt').read()if p.suffix=='.gz'else p.read_text(),parse_float=Decimal,parse_constant=invalid)

def pointer(d,path):
    if not path:return d
    need(path.startswith('/'),'JSON pointer must start with /')
    for s in path.split('/')[1:]:
        key=s.replace('~1','/').replace('~0','~')
        try:
            if isinstance(d,list):
                need(key.isdigit(),'invalid list index');d=d[int(key)]
            else:d=d[key]
        except (KeyError,IndexError,TypeError)as e:raise AuditError(f'pointer not found: {path}')from e
    return d

def numeric(v):
    need(not isinstance(v,bool)and isinstance(v,(str,int,Decimal,Fraction)),f'not an exact numeric value: {v!r}')
    try:return Fraction(v)
    except (ValueError,TypeError,ZeroDivisionError)as e:raise AuditError('invalid numeric value')from e

def compare(a,op,b):
    if op in ('eq','ne'):
        same=(type(a)==type(b) and a==b) if isinstance(a,(bool,str,list,dict))or isinstance(b,(bool,str,list,dict)) else a==b
        return same if op=='eq'else not same
    x,y=numeric(a),numeric(b)
    if op=='le':return x<=y
    if op=='lt':return x<y
    if op=='ge':return x>=y
    if op=='gt':return x>y
    raise AuditError('unknown comparison')

def audit(bundle,manifest):
    """Fail closed on mismatched bytes, missing pointers, regressions, or
    inconsistent claimed outcome. It is not a substitute for the repo verifier."""
    root=bundle.resolve();d=json_exact(manifest);need(d.get('schema')=='axiom-fleet/v1','schema')
    projects=d.get('projects');need(isinstance(projects,list)and projects,'empty project list')
    seen=set();rows=[]
    for p in projects:
        repo=p['repo'];need(repo not in seen,'duplicate repository');seen.add(repo)
        need(re.fullmatch(r'[A-Za-z0-9._-]+/[A-Za-z0-9._-]+',repo),'repository')
        for k in ('baseline_identity','verified_candidate_identity','scope','stopping_rule','limitations'):
            need(isinstance(p.get(k),str)and p[k].strip(),f'{repo}: missing {k}')
        arts=p.get('artifacts');need(isinstance(arts,dict)and arts,f'{repo}: artifacts')
        read={}
        for name,a in arts.items():
            q=under(root,a['path']);need(q.stat().st_size==a['bytes'],f'{repo}: artifact length')
            need(file_sha(q)==a['sha256'],f'{repo}: artifact SHA')
            if a.get('kind')=='json':read[name]=json_exact(q)
        def has_artifact(v):
            return isinstance(v,dict)and ('artifact'in v or ('sum'in v and isinstance(v['sum'],list)and bool(v['sum'])and all(has_artifact(x)for x in v['sum'])))
        def resolve(v):
            need(isinstance(v,dict),'reference required')
            if 'sum'in v:
                need(set(v)=={'sum'}and isinstance(v['sum'],list)and v['sum'],'invalid sum')
                return sum((numeric(resolve(x))for x in v['sum']),Fraction(0))
            if 'literal' in v:
                need(set(v)=={'literal'},'ambiguous literal')
                return v['literal']
            need(set(v)=={'artifact','pointer'}and v['artifact']in read,'JSON artifact reference')
            return pointer(read[v['artifact']],v['pointer'])
        ms=[];any_improved=False;primary=0
        for m in p['metrics']:
            need(has_artifact(m['before']) and has_artifact(m['after']),f'{repo}: observed metrics require artifact references')
            a=numeric(resolve(m['before']));b=numeric(resolve(m['after']))
            direction=m['direction'];need(direction in ('min','max'),'metric direction')
            improved=b<a if direction=='min' else b>a
            non_worse=b<=a if direction=='min' else b>=a
            if m.get('primary'):
                primary+=1;need(non_worse,f'{repo}: primary regression');any_improved|=improved
            if m.get('preserve',False):need(non_worse,f'{repo}: protected metric regression')
            gain=None if a==0 else (a-b)/abs(a) if direction=='min' else (b-a)/abs(a)
            ms.append(dict(name=m['name'],unit=m['unit'],before=str(a),after=str(b),direction=direction,improved=improved,non_worse=non_worse,gain_percent=None if gain is None else str(gain*100)))
        need(primary>0,f'{repo}: primary metric absent')
        outcome=p['outcome'];need(outcome in ('improved','retained'),'outcome')
        need((outcome=='improved')==any_improved,f'{repo}: inconsistent outcome')
        checks=[]
        for c in p['checks']:
            need(has_artifact(c['left']) or has_artifact(c['right']),f'{repo}: control requires evidence')
            a=resolve(c['left']);b=resolve(c['right'])
            need(compare(a,c['op'],b),f'{repo}: failed check {c["name"]}')
            checks.append(c['name'])
        need(checks,f'{repo}: no controls')
        rows.append(dict(repo=repo,outcome=outcome,baseline_identity=p['baseline_identity'],verified_candidate_identity=p['verified_candidate_identity'],metrics=ms,checks=checks,scope=p['scope'],stopping_rule=p['stopping_rule'],limitations=p['limitations'],artifact_count=len(arts)))
    return dict(schema='axiom-fleet-audit/v1',projects=rows,total_projects=len(rows),improved=sum(x['outcome']=='improved'for x in rows),retained=sum(x['outcome']=='retained'for x in rows),note='Artifact and arithmetic audit; scientific proof, correctness, and generalization scope remain repository-specific.')

def runner(plan,output,workers=5):
    """Explicit local command execution. Requires pinned working trees and
    commands supplied in the manifest, not shell text or external instructions.
    Captures exact argv, current commit, exit status, and receipt hashes."""
    d=json_exact(plan);need(d.get('schema')=='axiom-fleet-run/v1','run schema')
    base=plan.parent.resolve();output.mkdir(parents=True,exist_ok=True)
    jobs=d.get('jobs',[]);need(jobs,'no jobs')
    labels=[j['label']for j in jobs];need(len(set(labels))==len(labels),'duplicate job')
    need(all(re.fullmatch(r'[a-zA-Z0-9_-]+',v)for v in labels),'job label')
    def job(j):
        cwd=(base/j['cwd']).resolve()
        need(cwd.is_dir()and cwd.is_relative_to(base),'invalid cwd')
        head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=cwd,text=True).strip()
        need(head==j['commit'],'wrong repo commit')
        need(not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=cwd,text=True).strip(),'tracked source modifications')
        argv=j['argv'];need(isinstance(argv,list)and argv and all(isinstance(a,str)for a in argv),'argv')
        log=output/(j['label']+'.log')
        with log.open('wb')as f:
            p=subprocess.run(argv,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,timeout=j.get('timeout_seconds',600),check=False)
        receipts=[]
        for r in j.get('receipts',[]):
            q=under(cwd,r);receipts.append(dict(path=r,sha256=file_sha(q),bytes=q.stat().st_size))
        return dict(label=j['label'],commit=head,argv=argv,returncode=p.returncode,log_sha256=file_sha(log),receipts=receipts)
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers,len(jobs)))as pool:
        future={pool.submit(job,j):j['label']for j in jobs};results=[]
        for f in concurrent.futures.as_completed(future):
            try:results.append(f.result())
            except Exception as e:results.append(dict(label=future[f],error=str(e),returncode=None))
    results.sort(key=lambda r:r['label'])
    return dict(results=results,all_passed=all(r['returncode']==0 for r in results))
if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('audit');a.add_argument('bundle',type=Path);a.add_argument('manifest',type=Path);a.add_argument('output',type=Path)
    r=sub.add_parser('run');r.add_argument('plan',type=Path);r.add_argument('output',type=Path);r.add_argument('--workers',type=int,default=5)
    o=p.parse_args()
    if o.command=='audit':
        res=audit(o.bundle,o.manifest);o.output.write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
    else:
        res=runner(o.plan,o.output,o.workers);(o.output/'fleet-run.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2));sys.exit(0 if res['all_passed']else 1)
