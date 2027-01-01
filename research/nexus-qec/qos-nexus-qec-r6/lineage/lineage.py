"""Explicit caller-anchored, source-revision handoff; old checkpoint is read-only."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys,sqlite3
from fractions import Fraction
P=Path(__file__).resolve().parent
def req(x,m):
 if not x:raise ValueError(m)
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(x):
 def ex(a):
  if type(a) in (str,int,bool,type(None)):return
  if type(a)is list:
   for v in a:ex(v)
  elif type(a)is dict:
   for k,v in a.items():req(type(k)is str,'key');ex(v)
  else:raise ValueError('nonexact JSON')
 ex(x);return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def load(path,pin):
 p=Path(path).resolve();req(p.is_file()and h(p)==pin,'trusted source pin mismatch')
 n='lineage_'+pin[:16];s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s)
 sys.path.insert(0,str(p.parent));sys.modules[n]=m
 try:s.loader.exec_module(m)
 finally:sys.path.pop(0)
 return m
def contract(r):
 proof='risk_upper'in r;req(proof!=('empirical_error'in r),'metric kind')
 req(type(r['scope'])is str and r['scope'],'scope')
 res=r['resources'];req(type(res)is dict and res and all(type(v)is int and v>=0 for v in res.values()),'resource schema')
 c={'scope':r['scope'],'kind':'proof'if proof else 'empirical','contract':r.get('contract'),'resources':sorted(res)}
 if proof:req(type(r['risk_upper'])is str and 0<=Fraction(r['risk_upper'])<=1 and 'strata'not in r,'risk')
 else:
  z=r['empirical_error'];req(set(z)=={'fails','shots'} and type(z['shots'])is int and type(z['fails'])is int and 0<=z['fails']<=z['shots'] and z['shots']>0,'sample')
  c['shots']=z['shots'];c['strata']={}
  for k,v in sorted(r.get('strata',{}).items()):
   req(set(v)=={'fails','shots'} and type(v['shots'])is int and type(v['fails'])is int and 0<=v['fails']<=v['shots'] and v['shots']>0,'stratum');c['strata'][k]=v['shots']
 canonical(c);return c
def seeds_in(x):
 if type(x)is dict:
  for k,v in x.items():
   if k=='seed'and type(v)is int:yield v
   else:yield from seeds_in(v)
 elif type(x)is list:
  for v in x:yield from seeds_in(v)
def sources(adapter,path):
 req(callable(getattr(adapter,'source_paths',None)),'explicit child source paths required')
 paths={Path(path).resolve()}
 for p in adapter.source_paths():
  q=Path(p);paths.add((q if q.is_absolute()else Path(path).parent/q).resolve())
 req(all(p.is_file()for p in paths),'child source absent')
 return {str(p):h(p)for p in sorted(paths)}
def plan(work,identity,checkpoint,receipt_sha,verdict_path,verdict_sha,audit_path,audit_sha,child_path,child_sha,seeds,holdout):
 work=Path(work).resolve();rpath=work/'receipt.json';vp=Path(verdict_path).resolve()
 req(h(rpath)==receipt_sha and h(vp)==verdict_sha,'parent receipt/verdict anchor mismatch')
 a=load(audit_path,audit_sha);v=a.verify(work,identity,checkpoint);req(v==json.loads(vp.read_text())and v['passed'] and v['retained_anchor'],'parent audit mismatch')
 r=json.loads(rpath.read_text());fin=r['finalization']
 req(r['state']=='admitted' and r['passed'] is True and len(fin)==1 and fin[0]['status']=='complete' and fin[0]['selected']==r['incumbent'] and r['incumbent']!=r['baseline'],'parent not completed admitted')
 config=r['incumbent_config'];c=contract(r['incumbent_results'][0]);req(all(contract(z)==c for z in r['incumbent_results']),'parent contract mismatch')
 hold=[json.loads(j['result'])for j in r['jobs']if j['id']==r['incumbent']and j['seed']in r['fresh_panel_seeds']and j['state']=='complete']
 req(hold and all(contract(z)==c for z in hold),'parent fresh contract')
 used=set(r['source_manifest']['seeds']+r['fresh_panel_seeds'])
 for j in r['jobs']:
  if j['result']:used.update(seeds_in(json.loads(j['result'])))
 seeds=list(seeds);holdout=list(holdout);panel=seeds+holdout
 req(len(seeds)==2 and len(holdout)==1 and seeds==sorted(seeds) and len(set(panel))==len(panel)and all(type(x)is int and x>0 and x not in used for x in panel),'fresh seed collision/domain')
 child=load(child_path,child_sha)
 for f in ('baseline_from_parent','canonical_config','generate','evaluate','verify','source_paths','seed_panel'):
  req(callable(getattr(child,f,None)),'child does not explicitly support '+f)
 req(child.canonical_config(config)==config and child.baseline_from_parent(config)==config,'child canonical incumbent refusal')
 derived=child.seed_panel(config,panel)
 req(type(derived)is list and all(type(x)is int and x>0 and x not in used for x in derived)and len(set(derived))==len(derived)and set(panel)<=set(derived),'derived seed reuse/domain')
 return {'schema':'qec-anchored-lineage-v1','parent_work':str(work),'parent_identity':identity,'parent_checkpoint':checkpoint,'parent_receipt_sha256':receipt_sha,'parent_verdict':str(vp),'parent_verdict_sha256':verdict_sha,'audit_source':str(Path(audit_path).resolve()),'audit_sha256':audit_sha,'parent_incumbent_id':r['incumbent'],'incumbent_config':config,'compatible_contract':c,'parent_completed_evaluations':r['actual_completed_evaluations'],'parent_candidate_count':r['unique_candidates'],'parent_used_seed_digest':digest(sorted(used)),'parent_used_seeds':sorted(used),'child_adapter':str(Path(child_path).resolve()),'child_adapter_sha256':child_sha,'child_sources':sources(child,child_path),'child_seeds':seeds,'child_holdout':holdout,'child_incumbent_seed_panel':derived}
def read_plan(path,pin):
 p=Path(path).resolve();req(h(p)==pin,'plan anchor mismatch');j=json.loads(p.read_text());req(j['schema']=='qec-anchored-lineage-v1','plan schema')
 req(all(Path(p).is_file()and h(p)==v for p,v in j['child_sources'].items()),'child source changed')
 return j
def wrapper(plan_path,plan_sha):
 j=read_plan(plan_path,plan_sha);c=load(j['child_adapter'],j['child_adapter_sha256'])
 req(c.baseline_from_parent(j['incumbent_config'])==j['incumbent_config'],'incumbent changed')
 def canonical_config(x):
  y=c.canonical_config(x);req(type(y)is dict and canonical(y)==canonical(c.canonical_config(y)),'noncanonical child');return y
 def baseline_config():return canonical_config(j['incumbent_config'])
 used=set(j['parent_used_seeds']);req(digest(sorted(used))==j['parent_used_seed_digest'],'parent seed set digest')
 panel=j['child_seeds']+j['child_holdout']
 def check_seeds(x,base_panel):
  q=c.seed_panel(x,base_panel);req(type(q)is list and all(type(z)is int and z>0 and z not in used for z in q) and len(set(q))==len(q) and set(base_panel)<=set(q),'candidate derived seed collision/domain');return set(q)
 def generate(i,b):
  xs=c.generate(i,b);req(type(xs)is list,'candidate list')
  for x in xs:check_seeds(canonical_config(x),panel)
  return xs
 def evaluate(x,s,o):
  req(s in panel,'seed outside child panel');expected=check_seeds(x,[s])
  r=c.evaluate(x,s,o);req(contract(r)==j['compatible_contract'],'child contract drift');req(set(seeds_in(r))<=expected,'undeclared actual seed');return r
 def verify(x,s,r,o):
  return s in panel and set(seeds_in(r))<=check_seeds(x,[s]) and contract(r)==j['compatible_contract'] and c.verify(x,s,r,o)is True
 def source_paths():return [Path(plan_path).resolve(),Path(__file__).resolve(),*map(Path,j['child_sources'])]
 return {k:v for k,v in locals().items()if k in ('canonical_config','baseline_config','generate','evaluate','verify','source_paths')}
def launch(plan_path,plan_sha,work,engine_path,engine_sha,max_jobs,max_rounds,anchor=None):
 pp=Path(plan_path).resolve();j=read_plan(pp,plan_sha)
 # Re-audit immutable parent using externally anchored plan; no old adapter evaluations.
 recomputed=plan(j['parent_work'],j['parent_identity'],j['parent_checkpoint'],j['parent_receipt_sha256'],j['parent_verdict'],j['parent_verdict_sha256'],j['audit_source'],j['audit_sha256'],j['child_adapter'],j['child_adapter_sha256'],j['child_seeds'],j['child_holdout'])
 req(recomputed==j,'parent/child plan drift')
 wd=Path(work).resolve();parent=Path(j['parent_work']).resolve();req(wd!=parent and not wd.is_relative_to(parent)and not parent.is_relative_to(wd),'child work overlaps parent')
 wd.mkdir(parents=True,exist_ok=True);wp=wd/'lineage_adapter.py';ls=Path(__file__).resolve();script=f"""import importlib.util
from pathlib import Path
import hashlib,sys
p=Path({str(ls)!r})
assert hashlib.sha256(p.read_bytes()).hexdigest()=={h(ls)!r}
s=importlib.util.spec_from_file_location('anchored_lineage_wrapper',p);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
globals().update(m.wrapper({str(pp)!r},{plan_sha!r}))
"""
 if wp.exists():req(wp.read_text()==script,'child wrapper changed')
 else:wp.write_text(script)
 e=load(engine_path,engine_sha);e.SEEDS=tuple(j['child_seeds']);e.HOLDOUT=tuple(j['child_holdout']);e.VERSION='qec-r6-anchored-lineage-v1'
 class ChildEngine(e.Engine):
  def resultset(self,cid,seeds=None):return super().resultset(cid,e.SEEDS if seeds is None else seeds)
  def refused(self,cid,seeds=None):return super().refused(cid,e.SEEDS if seeds is None else seeds)
  def execute(self,cid,max_jobs,kill_after,seeds=None):return super().execute(cid,max_jobs,kill_after,e.SEEDS if seeds is None else seeds)
 eng=ChildEngine(wp,wd,anchor)
 try:r=eng.run(max_jobs,max_rounds)
 finally:eng.close()
 req(r['identity']!=j['parent_identity'] and r['source_manifest']['seeds']==j['child_seeds'],'child identity/seed invariant')
 base=[x for x in r['jobs']if x['id']==r['baseline']and x['seed']in j['child_seeds']]
 req(len(base)==len(j['child_seeds'])and all(x['state']=='complete'for x in base),'child baseline incomplete or refused')
 vals=[json.loads(x['result'])for x in base];req(all(contract(x)==j['compatible_contract']for x in vals),'fresh baseline contract drift')
 req(h(Path(j['parent_work'])/'receipt.json')==j['parent_receipt_sha256'],'parent receipt changed')
 aud=load(j['audit_source'],j['audit_sha256']);req(aud.verify(j['parent_work'],j['parent_identity'],j['parent_checkpoint'])['passed'],'parent checkpoint changed')
 # Verify fresh baseline artifacts independently through pinned child adapter.
 child=load(j['child_adapter'],j['child_adapter_sha256'])
 for x,val in zip(base,vals):
  out=(wd/x['output']).resolve();req(out.is_relative_to(wd)and child.verify(j['incumbent_config'],x['seed'],val,out)is True,'fresh baseline verification')
 return {'passed':True,'plan_sha256':plan_sha,'parent_checkpoint':j['parent_checkpoint'],'parent_unchanged':True,'parent_admitted_incumbent_config':j['incumbent_config'],'parent_old_candidates_replayed':0,'child_identity':r['identity'],'child_checkpoint':r['checkpoint_sha256'],'child_receipt_sha256':h(wd/'receipt.json'),'child_state':r['state'],'child_seed_panel':j['child_seeds'],'child_fresh_baseline_evaluations':len(base),'child_fresh_baseline_results':vals,'child_total_completed_evaluations':r['actual_completed_evaluations'],'compatible_contract':j['compatible_contract']}
def main():
 a=argparse.ArgumentParser();sub=a.add_subparsers(dest='cmd',required=True)
 p=sub.add_parser('plan')
 for k in ('work','identity','checkpoint','receipt-sha','verdict-path','verdict-sha','audit-path','audit-sha','child-path','child-sha','out'):p.add_argument('--'+k,required=True)
 p.add_argument('--seeds',type=int,nargs=2,required=True);p.add_argument('--holdout',type=int,nargs=1,required=True)
 l=sub.add_parser('launch')
 for k in ('plan-path','plan-sha','work','engine-path','engine-sha','out'):l.add_argument('--'+k,required=True)
 l.add_argument('--max-jobs',type=int,default=2);l.add_argument('--max-rounds',type=int,default=1);l.add_argument('--anchor')
 x=vars(a.parse_args());cmd=x.pop('cmd');out=Path(x.pop('out'))
 r=plan(**x)if cmd=='plan'else launch(**x);out.write_bytes(canonical(r)+b'\n');print(h(out))
if __name__=='__main__':main()
