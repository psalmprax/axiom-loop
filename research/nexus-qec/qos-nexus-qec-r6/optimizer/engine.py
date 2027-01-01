"""Transactional proof-gated recursive optimizer. Trusted adapter source; untrusted result bytes."""
import argparse,contextlib,fcntl,hashlib,importlib.util,json,os,sqlite3,sys,time,uuid
from fractions import Fraction
from pathlib import Path
if not __debug__:raise RuntimeError('QEC evidence checks require Python assertions')
D=Path(__file__).resolve().parent
SEEDS=(202701030701,202701030711)
HOLDOUT=(202701039901,)
VERSION='qec-r6-loop-v1'
def exact(x):
 if type(x) in (str,int,bool,type(None)):return
 if type(x)is list:
  for v in x:exact(v)
 elif type(x)is dict:
  for k,v in x.items():
   if type(k)is not str:raise ValueError('non-string JSON key')
   exact(v)
 else:raise ValueError('nonexact JSON type: '+str(type(x)))
def canonical(x):exact(x);return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb')as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def load(path):
 path=Path(path).resolve();name='qec_adapter_'+sha(path)[:16];s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s)
 sys.path.insert(0,str(path.parent));sys.modules[name]=m;s.loader.exec_module(m);sys.path.pop(0)
 for n in ('generate','evaluate','verify'):
  if not callable(getattr(m,n,None)):raise ValueError('missing adapter function '+n)
 paths=[path,D/'engine.py']
 if callable(getattr(m,'source_paths',None)):
  paths.extend(m.source_paths())
 elif hasattr(m,'SOURCE_PATHS'):paths.extend(m.SOURCE_PATHS)
 out={}
 for q in paths:
  q=Path(q);q=q if q.is_absolute()else path.parent/q;q=q.resolve()
  if not q.is_file():raise ValueError('source pin absent '+str(q))
  out[str(q)]=sha(q)
 manifest={'version':VERSION,'adapter':str(path),'sources':out,'seeds':list(SEEDS),'fresh_admission_seeds':list(HOLDOUT)}
 return m,manifest
def cfg(m,c):
 v=m.canonical_config(c)if callable(getattr(m,'canonical_config',None))else c
 if type(v)is not dict:raise ValueError('config not dict')
 canonical(v);return v
def candidate_id(identity,c):return digest({'identity':identity,'config':c})
def nonnegative(x):
 if type(x)is not int or x<0:raise ValueError('nonnegative int required')
 return x
def empirical(e):
 if type(e)is not dict or set(e)!={'fails','shots'}:raise ValueError('empirical format')
 f=nonnegative(e['fails']);n=nonnegative(e['shots'])
 if not n or f>n:raise ValueError('bad denominator')
 return f,n
def validate_result(r,out):
 canonical(r)
 if not isinstance(r.get('scope'),str)or not r['scope']:raise ValueError('scope absent')
 if ('risk_upper'in r)==('empirical_error'in r):raise ValueError('one metric kind only')
 if 'risk_upper'in r:
  if type(r['risk_upper'])is not str:raise ValueError('exact risk string required')
  q=Fraction(r['risk_upper'])
  if not 0<=q<=1:raise ValueError('bad exact risk upper')
  if 'strata'in r:raise ValueError('empirical strata with risk')
 else:
  empirical(r['empirical_error'])
  if 'strata'in r:
   if type(r['strata'])is not dict or not r['strata']:raise ValueError('bad strata')
   for e in r['strata'].values():empirical(e)
 if type(r.get('resources'))is not dict or not r['resources']:raise ValueError('resources absent')
 for v in r['resources'].values():nonnegative(v)
 art=r.get('artifacts')
 if type(art)is not dict or not art:raise ValueError('artifacts absent')
 base=Path(out).resolve()
 for name,h in art.items():
  p=Path(name)
  if p.is_absolute()or '..'in p.parts or len(h)!=64:raise ValueError('bad artifact path/hash')
  q=(base/p).resolve()
  if not q.is_relative_to(base)or not q.is_file()or sha(q)!=h:raise ValueError('artifact mismatch '+name)
 return True
def vector(r):
 risk='risk_upper'in r
 metrics=[Fraction(r['risk_upper'])]if risk else [Fraction(empirical(r['empirical_error'])[0],1)]
 contract={'scope':r['scope'],'explicit_contract':r.get('contract'),'kind':'exact_bound'if risk else'empirical','resources':sorted(r['resources'])}
 if not risk:
  contract['shots']=r['empirical_error']['shots'];contract['strata']={k:x['shots']for k,x in sorted(r.get('strata',{}).items())}
  metrics += [Fraction(x['fails'],1)for _,x in sorted(r.get('strata',{}).items())]
 metrics += [Fraction(v,1)for _,v in sorted(r['resources'].items())]
 return contract,metrics
def compare(c,b):
 # Match same seeds and every stratum/resource per seed. Empirical only finite panel.
 if len(c)!=len(b)or not c:return False,False
 pairs=[(vector(x),vector(y))for x,y in zip(c,b)]
 if any(a!=d for (a,v),(d,w)in pairs):return False,False
 nonworse=all(i<=j for (a,v),(d,w)in pairs for i,j in zip(v,w))
 strict=any(i<j for (a,v),(d,w)in pairs for i,j in zip(v,w))
 return nonworse and strict,True

class Engine:
 def __init__(self,adapter,work,anchor=None):
  self.m,self.manifest=load(adapter);self.identity=digest(self.manifest);self.work=Path(work).resolve();self.work.mkdir(parents=True,exist_ok=True)
  self.lock=open(self.work/'writer.lock','a+b')
  self.db=None
  try:
   fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   self._open(anchor)
  except BaseException:
   self.close()
   raise
 def _open(self,anchor):
  self.db=sqlite3.connect(self.work/'checkpoint.sqlite',isolation_level=None);self.db.row_factory=sqlite3.Row
  self.db.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON;
   CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS candidates(id TEXT PRIMARY KEY,config TEXT NOT NULL,first_round INTEGER NOT NULL);
   CREATE TABLE IF NOT EXISTS jobs(id TEXT NOT NULL,seed INTEGER NOT NULL,state TEXT NOT NULL,attempt INTEGER NOT NULL DEFAULT 0,token TEXT,output TEXT,result TEXT,result_sha TEXT,error TEXT,PRIMARY KEY(id,seed),FOREIGN KEY(id) REFERENCES candidates(id));
   CREATE TABLE IF NOT EXISTS finalization(id INTEGER PRIMARY KEY CHECK(id=1),provisional TEXT NOT NULL,baseline TEXT NOT NULL,status TEXT NOT NULL,selected TEXT,dev_state TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS rounds(number INTEGER PRIMARY KEY,incumbent TEXT NOT NULL,proposals TEXT NOT NULL,status TEXT NOT NULL,selected TEXT,frontier TEXT);
  ''')
  old=self.db.execute("SELECT v FROM meta WHERE k='identity'").fetchone()
  if old is None:
   if anchor is not None:raise ValueError('anchor for nonexistent checkpoint')
   if callable(getattr(self.m,'baseline_config',None)):base=cfg(self.m,self.m.baseline_config())
   else:
    a=self.m.generate(0,None)
    if not isinstance(a,list)or not a:raise ValueError('baseline required')
    base=cfg(self.m,a[0])
   bid=candidate_id(self.identity,base)
   self.db.execute('BEGIN IMMEDIATE')
   self.db.executemany('INSERT INTO meta VALUES(?,?)',[('identity',self.identity),('manifest',canonical(self.manifest).decode()),('baseline',bid)])
   self.insert(base,-1);self.db.execute('COMMIT')
  elif old[0]!=self.identity:raise ValueError('adapter/engine/source/seed identity changed; explicit migration required')
  if anchor is not None and anchor!=self.snapshot_sha():raise ValueError('checkpoint anchor mismatch')
  self.validate_all(reverify=anchor is None)
  # Crashed attempt may be incomplete; stale worker fenced by exclusive process lock and token.
  self.db.execute("UPDATE jobs SET state='pending',token=NULL,error='abandoned interrupted attempt' WHERE state='running'")
 def getmeta(self,k):return self.db.execute('SELECT v FROM meta WHERE k=?',(k,)).fetchone()[0]
 def insert(self,c,r):
  cid=candidate_id(self.identity,c)
  cur=self.db.execute('INSERT OR IGNORE INTO candidates VALUES(?,?,?)',(cid,canonical(c).decode(),r))
  if cur.rowcount:
   self.db.executemany("INSERT INTO jobs(id,seed,state) VALUES(?,?,'pending')",[(cid,s)for s in SEEDS])
  return cid
 def config(self,cid):return json.loads(self.db.execute('SELECT config FROM candidates WHERE id=?',(cid,)).fetchone()[0])
 def jobs(self,cid):return list(self.db.execute('SELECT * FROM jobs WHERE id=? ORDER BY seed',(cid,)))
 def resultset(self,cid,seeds=SEEDS):
  js=[j for j in self.jobs(cid)if j['seed']in seeds]
  if len(js)!=len(seeds)or any(j['state']!='complete'for j in js):return None
  return [json.loads(j['result'])for j in js]
 def snapshot(self):
  return {t:[dict(x)for x in self.db.execute(f'SELECT * FROM {t} ORDER BY '+({'meta':'k','candidates':'id','jobs':'id,seed','rounds':'number','finalization':'id'}[t]))]for t in ('meta','candidates','jobs','rounds','finalization')}
 def snapshot_sha(self):return digest(self.snapshot())
 def output_path(self,j):
  p=(self.work/j['output']).resolve()
  if not p.is_relative_to(self.work):raise ValueError('output escaped checkpoint')
  return p
 def choose(self,inc,proposals,roundno):
  base=self.resultset(inc)
  if not base:raise ValueError('missing incumbent result')
  ids=sorted(set([inc]+proposals+[r[0]for r in self.db.execute("SELECT id FROM candidates WHERE first_round<=?",(roundno,))]))
  valid=[i for i in ids if self.resultset(i)and compare(self.resultset(i),base)[1]]
  # Strict dominance includes all matched seeds, scope, shots, strata and resource dimensions.
  winners=[i for i in valid if compare(self.resultset(i),base)[0]]
  front=[i for i in valid if not any(j!=i and compare(self.resultset(j),self.resultset(i))[0]for j in valid)]
  # Pick deterministic Pareto winner, never a resource/risk tradeoff against incumbent.
  winner=min((i for i in front if i in winners),default=inc)
  return winner,front
 def validate_all(self,reverify):
  if json.loads(self.getmeta('manifest'))!=self.manifest:raise ValueError('manifest tampered')
  fin=self.db.execute('SELECT * FROM finalization').fetchone();known=set()
  for c in self.db.execute('SELECT * FROM candidates'):
   v=json.loads(c['config'])
   if cfg(self.m,v)!=v or candidate_id(self.identity,v)!=c['id']:raise ValueError('candidate identity mismatch')
   known.add(c['id']);js=self.jobs(c['id'])
   expected_seeds=SEEDS+HOLDOUT if fin and fin['provisional']!=fin['baseline'] and c['id']in (fin['provisional'],fin['baseline'])else SEEDS
   if tuple(x['seed']for x in js)!=expected_seeds:raise ValueError('seed panel mismatch')
   for j in js:
    if j['state'] not in ('pending','running','complete','refused'):raise ValueError('invalid job state')
    if j['state']=='complete':
     r=json.loads(j['result']);out=self.output_path(j)
     if digest(r)!=j['result_sha']:raise ValueError('result digest mismatch')
     validate_result(r,out)
     if reverify and self.m.verify(v,j['seed'],r,out)is not True:raise ValueError('independent checkpoint verification refused')
  inc=self.getmeta('baseline')
  if inc not in known:raise ValueError('missing baseline')
  old=self.config(inc);baseline=cfg(self.m,self.m.baseline_config())if callable(getattr(self.m,'baseline_config',None))else cfg(self.m,self.m.generate(0,None)[0])
  if old!=baseline:raise ValueError('baseline tampered')
  active=False
  for i,row in enumerate(self.db.execute('SELECT * FROM rounds ORDER BY number')):
   if active or row['number']!=i or row['incumbent']!=inc:raise ValueError('round chain mismatch')
   ids=json.loads(row['proposals'])
   if len(ids)!=len(set(ids))or any(x not in known for x in ids):raise ValueError('invalid proposal identities')
   expected=sorted(set(candidate_id(self.identity,cfg(self.m,x))for x in self.m.generate(i,self.config(inc))))
   if sorted(ids)!=expected:raise ValueError('proposal generator mismatch')
   if row['status']=='complete':
    if any(self.resultset(x)is None and not self.refused(x) for x in ids):raise ValueError('completed round contains incomplete/unverified')
    win,front=self.choose(inc,ids,i)
    if win!=row['selected']or front!=json.loads(row['frontier']):raise ValueError('promotion/frontier tampered')
    inc=win
   elif row['status']=='active':active=True
   else:raise ValueError('round status mismatch')
  if fin:
   if active or fin['provisional']!=inc or fin['baseline']!=self.getmeta('baseline'):raise ValueError('fresh admission lineage mismatch')
   if fin['status']=='complete':
    win=fin['baseline'];b=self.resultset(win,HOLDOUT);c=self.resultset(fin['provisional'],HOLDOUT)
    if fin['provisional']==win:pass
    elif b and c and compare(c,b)[0]:win=fin['provisional']
    elif b is None:raise ValueError('fresh baseline unavailable')
    if fin['selected']!=win:raise ValueError('fresh admission selection mismatch')
   elif fin['status']!='active':raise ValueError('bad admission state')
 def refused(self,cid,seeds=SEEDS):
  return any(j['seed'] in seeds and j['state']=='refused'for j in self.jobs(cid))
 def execute(self,cid,max_jobs,kill_after,seeds=SEEDS):
  for j in self.jobs(cid):
   if j['seed'] not in seeds:continue
   if j['state']=='complete':continue
   if j['state']=='refused':return 'refused'
   complete=self.db.execute("SELECT COUNT(*) FROM jobs WHERE state='complete'").fetchone()[0]
   if complete>=max_jobs:return 'budget'
   token=uuid.uuid4().hex;attempt=j['attempt']+1;rel=Path('attempts')/cid/str(j['seed'])/f'{attempt}-{token}';out=self.work/rel;out.mkdir(parents=True)
   self.db.execute('BEGIN IMMEDIATE')
   cur=self.db.execute("UPDATE jobs SET state='running',attempt=?,token=?,output=?,error=NULL WHERE id=? AND seed=? AND state='pending'",(attempt,token,str(rel),cid,j['seed']))
   if cur.rowcount!=1:self.db.execute('ROLLBACK');raise ValueError('claim conflict')
   self.db.execute('COMMIT')
   if any(sha(p)!=h for p,h in self.manifest['sources'].items()):raise ValueError('source changed')
   try:
    c=self.config(cid);r=self.m.evaluate(c,j['seed'],out);validate_result(r,out)
    if self.m.verify(c,j['seed'],r,out)is not True:raise ValueError('independent verification refused')
    validate_result(r,out) # verifier cannot mutate evidence unnoticed
    if any(sha(p)!=h for p,h in self.manifest['sources'].items()):raise ValueError('source changed during evaluation')
    self.db.execute('BEGIN IMMEDIATE')
    cur=self.db.execute("UPDATE jobs SET state='complete',token=NULL,result=?,result_sha=? WHERE id=? AND seed=? AND state='running' AND token=?",(canonical(r).decode(),digest(r),cid,j['seed'],token))
    if cur.rowcount!=1:self.db.execute('ROLLBACK');raise ValueError('stale fencing token')
    self.db.execute('COMMIT')
   except Exception as e:
    if self.db.in_transaction:self.db.execute('ROLLBACK')
    self.db.execute("UPDATE jobs SET state='refused',token=NULL,error=? WHERE id=? AND seed=? AND token=?",(type(e).__name__+': '+str(e),cid,j['seed'],token))
    if any(sha(p)!=h for p,h in self.manifest['sources'].items()):raise ValueError('source changed') from e
    return 'refused'
   if kill_after is not None and complete+1>=kill_after:os._exit(73)
  return 'complete'
 def run(self,max_jobs=100,max_rounds=4,kill_after=None):
  state='budget';inc=self.getmeta('baseline')
  fin=self.db.execute('SELECT * FROM finalization').fetchone()
  if fin:return self.finalize(fin['provisional'],fin['dev_state'],max_jobs,max_rounds,kill_after)
  st=self.execute(inc,max_jobs,kill_after)
  if st!='complete':return self.receipt(st,inc,max_jobs,max_rounds)
  prev=list(self.db.execute('SELECT * FROM rounds WHERE status="complete" ORDER BY number'));stalled=0
  for row in prev:
   stalled=stalled+1 if row['selected']==inc else 0;inc=row['selected']
  if stalled>=2:return self.finalize(inc,'plateau',max_jobs,max_rounds,kill_after)
  for n in range(len(prev),max_rounds):
   row=self.db.execute('SELECT * FROM rounds WHERE number=?',(n,)).fetchone()
   if row is None:
    props=self.m.generate(n,self.config(inc));assert isinstance(props,list)
    self.db.execute('BEGIN IMMEDIATE')
    ids=sorted(set(self.insert(cfg(self.m,x),n)for x in props))
    self.db.execute("INSERT INTO rounds VALUES(?,?,?,'active',NULL,NULL)",(n,inc,canonical(ids).decode()))
    self.db.execute('COMMIT')
   else:ids=json.loads(row['proposals'])
   # Existing evaluated candidates reused without reevaluation.
   novel=any(self.db.execute('SELECT first_round FROM candidates WHERE id=?',(x,)).fetchone()[0]==n for x in ids)
   for cid in ids:
    st=self.execute(cid,max_jobs,kill_after)
    if st=='budget':return self.receipt(st,inc,max_jobs,max_rounds)
    if st=='refused':continue # candidate rollback; keep independent alternatives
   sel,front=self.choose(inc,ids,n)
   self.db.execute("UPDATE rounds SET status='complete',selected=?,frontier=? WHERE number=?",(sel,canonical(front).decode(),n))
   stalled=stalled+1 if sel==inc else 0;inc=sel
   if (not novel and stalled)or stalled>=2:state='plateau';break
  return self.finalize(inc,state if state!='budget'else'round_budget',max_jobs,max_rounds,kill_after)
 def finalize(self,inc,dev_state,max_jobs,max_rounds,kill_after):
  baseline=self.getmeta('baseline');fin=self.db.execute('SELECT * FROM finalization').fetchone()
  if fin is None:
   self.db.execute('BEGIN IMMEDIATE')
   self.db.execute("INSERT INTO finalization VALUES(1,?,?,'active',NULL,?)",(inc,baseline,dev_state))
   if inc!=baseline:self.db.executemany("INSERT INTO jobs(id,seed,state) VALUES(?,?,'pending')",[(x,s)for x in (inc,baseline)for s in HOLDOUT])
   self.db.execute('COMMIT')
  if fin and fin['status']=='complete':
   return self.receipt('admitted'if fin['selected']!=baseline else'rollback_or_unchanged',fin['selected'],max_jobs,max_rounds)
  winner=baseline
  if inc!=baseline:
   b=self.execute(baseline,max_jobs,kill_after,HOLDOUT)
   if b!='complete':return self.receipt('fresh_'+b,baseline,max_jobs,max_rounds)
   x=self.execute(inc,max_jobs,kill_after,HOLDOUT)
   if x=='budget':return self.receipt('fresh_budget',baseline,max_jobs,max_rounds)
   if x=='complete' and compare(self.resultset(inc,HOLDOUT),self.resultset(baseline,HOLDOUT))[0]:winner=inc
  self.db.execute("UPDATE finalization SET status='complete',selected=? WHERE id=1",(winner,))
  return self.receipt('admitted'if winner!=baseline else'rollback_or_unchanged',winner,max_jobs,max_rounds)
 def receipt(self,state,inc,max_jobs,max_rounds):
  s=self.snapshot();completed=sum(j['state']=='complete'for j in s['jobs']);attempts=sum(j['attempt']for j in s['jobs'])
  out={'passed':state not in ('refused','fresh_refused'),'state':state,'identity':self.identity,'source_manifest':self.manifest,'checkpoint_sha256':digest(s),'baseline':self.getmeta('baseline'),'incumbent':inc,'incumbent_config':self.config(inc),'incumbent_results':self.resultset(inc),'actual_completed_evaluations':completed,'attempts':attempts,'unique_candidates':len(s['candidates']),'max_jobs':max_jobs,'max_rounds':max_rounds,'rounds':s['rounds'],'finalization':s['finalization'],'fresh_panel_seeds':list(HOLDOUT),'refused_jobs':sum(j['state']=='refused'for j in s['jobs']),'jobs':s['jobs'],'scope':'seed-matched conservative Pareto; exact bound or finite empirical panel according to adapter. No cross-contract substitution. Non-dominated tradeoffs retained only, not silently promoted.'}
  p=self.work/'receipt.json';tmp=p.with_suffix('.tmp');tmp.write_bytes(canonical(out));os.replace(tmp,p)
  return out
 def close(self):
  try:
   if self.db is not None:self.db.close()
  finally:self.lock.close()
def main():
 p=argparse.ArgumentParser();p.add_argument('adapter');p.add_argument('work');p.add_argument('--max-jobs',type=int,default=100);p.add_argument('--max-rounds',type=int,default=4);p.add_argument('--anchor');p.add_argument('--kill-after',type=int);a=p.parse_args()
 e=Engine(a.adapter,a.work,a.anchor)
 try:r=e.run(a.max_jobs,a.max_rounds,a.kill_after);print(json.dumps({k:v for k,v in r.items()if k not in ('jobs','rounds','source_manifest','incumbent_results')},sort_keys=True))
 finally:e.close()
if __name__=='__main__':main()
