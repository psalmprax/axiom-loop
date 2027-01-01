"""Atomic exact optimization journal, no external code execution or trust of pass flags."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import argparse,hashlib,inspect,json,sqlite3,time,zlib,gzip
try:
 from .semantic_proof import canonical,digest,validate,metric,strict_pareto,verify,ProofRefusal,VERSION,DEFAULT_LIMITS
 from . import passes
except ImportError:
 from semantic_proof import canonical,digest,validate,metric,strict_pareto,verify,ProofRefusal,VERSION,DEFAULT_LIMITS
 import passes
HERE=Path(__file__).parent
SCHEMA='qos.optimizer.journal.v1'
MAX_ARTIFACT=512*1024*1024
class JournalError(ValueError):pass
@dataclass(frozen=True)
class Pass:
 name:str
 version:str
 transform:object
 dependencies:tuple=()
 def manifest(self):
  if type(self.name)is not str or type(self.version)is not str or not self.name or not self.version or not callable(self.transform):raise JournalError('invalid pass registration')
  try:
   src=Path(inspect.getsourcefile(self.transform));source=inspect.getsource(self.transform)
  except (TypeError,OSError)as e:raise JournalError('pass source unavailable')from e
  fs=[src,*map(Path,self.dependencies)]
  files=[{'name':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in fs]
  m={'name':self.name,'version':self.version,'function_source_sha256':hashlib.sha256(source.encode()).hexdigest(),'files':files}
  return {**m,'fingerprint':digest(m)}

def default_registry():
 deps=tuple(passes.R2/x for x in ('optimizer.py','optimizer_v2.py','optimizer_v3.py'))
 return [Pass('rank_geometry_v3','1',passes.v3_deep,deps),Pass('disjoint_inverse','1',passes.local_cancel,(HERE.parent/'local'/'disjoint_cancel.py',HERE/'semantic_proof.py')),Pass('rank_geometry_refeed','1',passes.v3_refeed,deps)]

def _registry(registry):
 r=default_registry()if registry is None else list(registry)
 if not r or len(r)>128 or any(not isinstance(x,Pass)for x in r)or len({x.name for x in r})!=len(r):raise JournalError('invalid pass registry')
 return r,[x.manifest()for x in r]

def semantics_identity():
 return {'version':VERSION,'source_sha256':hashlib.sha256((HERE/'semantic_proof.py').read_bytes()).hexdigest(),'default_limits':DEFAULT_LIMITS}

def _engine(manifest):return digest({'schema':SCHEMA,'engine_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'semantics':semantics_identity(),'registry':manifest})
def engine_identity(registry=None):return _engine(_registry(registry)[1])

def _limits(x):
 d=DEFAULT_LIMITS.copy()
 if x is not None:
  if type(x)is not dict or not set(x)<=set(d)or any(type(v)is not int or not(1<=v<=d[k])for k,v in x.items()):raise JournalError('invalid proof limits')
  d.update(x)
 return d

def _pass_key(m,limits):return digest({'fingerprint':m['fingerprint'],'proof_limits':limits})

def _connect(path):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(p,timeout=120,isolation_level=None)
 db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA busy_timeout=120000');db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=FULL')
 db.executescript('''CREATE TABLE IF NOT EXISTS artifacts(hash TEXT PRIMARY KEY, raw_size INTEGER NOT NULL, payload BLOB NOT NULL);
 CREATE TABLE IF NOT EXISTS jobs(lineage TEXT PRIMARY KEY, source TEXT NOT NULL REFERENCES artifacts(hash), semantics TEXT NOT NULL, best TEXT NOT NULL REFERENCES artifacts(hash), head TEXT NOT NULL, n INTEGER NOT NULL CHECK(n>=0));
 CREATE TABLE IF NOT EXISTS attempts(lineage TEXT NOT NULL REFERENCES jobs(lineage), seq INTEGER NOT NULL, input TEXT NOT NULL, attempt_key TEXT NOT NULL, record TEXT NOT NULL, PRIMARY KEY(lineage,seq), UNIQUE(lineage,input,attempt_key));''')
 return db

def _artifact(db,c):
 raw=canonical(c);h=hashlib.sha256(raw).hexdigest()
 if len(raw)>MAX_ARTIFACT:raise JournalError('artifact size cap')
 if db.execute('SELECT 1 FROM artifacts WHERE hash=?',(h,)).fetchone()is None:
  db.execute('INSERT INTO artifacts VALUES (?,?,?)',(h,len(raw),zlib.compress(raw,6)))
 # Existing hash collision/corrupt payload cannot be silently retained.
 _load(db,h)
 return h

def _load(db,h):
 row=db.execute('SELECT raw_size,payload FROM artifacts WHERE hash=?',(h,)).fetchone()
 if row is None:raise JournalError('missing checkpoint artifact')
 n,b=row
 if type(n)is not int or not 1<=n<=MAX_ARTIFACT:raise JournalError('invalid checkpoint artifact size')
 try:
  z=zlib.decompressobj();raw=z.decompress(b,n+1)
  if len(raw)!=n or not z.eof or z.unused_data or z.unconsumed_tail:raise JournalError('artifact length/stream mismatch')
  if hashlib.sha256(raw).hexdigest()!=h:raise JournalError('artifact hash mismatch')
  x=json.loads(raw)
  if canonical(x)!=raw:raise JournalError('artifact not canonical')
  validate(x)
  return x
 except (zlib.error,json.JSONDecodeError,ProofRefusal)as e:raise JournalError('corrupt artifact')from e

def _lineage(source):return digest({'schema':SCHEMA,'source_sha256':source,'semantics':semantics_identity()})
def _anchor(lineage):return digest({'lineage':lineage,'journal':'genesis'})

def _chain(source,records,lineage):
 if type(records)is not list:raise JournalError('journal records must be ordered list')
 head=_anchor(lineage);best=digest(source);m=metric(source);naccept=0;seen=set()
 for i,r in enumerate(records,1):
  required={'seq','prior_head','input_sha256','input_metric','pass','attempt_key','proof_limits','candidate_sha256','candidate_metric','decision','reason','proof','output_sha256','output_metric','record_sha256'}
  if type(r)is not dict or set(r)!=required:raise JournalError('malformed journal record')
  bare={k:v for k,v in r.items()if k!='record_sha256'}
  if r['seq']!=i or r['prior_head']!=head or r['record_sha256']!=digest(bare)or r['input_sha256']!=best or r['input_metric']!=m:raise JournalError('journal chain discontinuity')
  pm=r['pass'];f=pm.get('fingerprint')if type(pm)is dict else None
  if type(f)is not str or digest({k:v for k,v in pm.items()if k!='fingerprint'})!=f or _pass_key(pm,_limits(r['proof_limits']))!=r['attempt_key']:raise JournalError('pass fingerprint mismatch')
  key=(best,r['attempt_key'])
  if key in seen:raise JournalError('duplicate completed attempt')
  seen.add(key)
  if r['decision']=='accepted':
   p=r['proof'];cm=r['candidate_metric']
   if not isinstance(p,dict)or p.get('passed')is not True or p.get('version')!=VERSION or p.get('source_sha256')!=best or p.get('candidate_sha256')!=r['candidate_sha256']or p.get('source_metric')!=m or p.get('candidate_metric')!=cm or p.get('limits')!=r['proof_limits'] or not strict_pareto(m,cm)or r['output_sha256']!=r['candidate_sha256']or r['output_metric']!=cm or r['reason']!='strict_pareto_exact':raise JournalError('invalid accepted selection or proof')
   best=r['output_sha256'];m=cm;naccept+=1
  elif r['decision']=='rejected':
   if r['output_sha256']!=best or r['output_metric']!=m or r['proof']is not None:raise JournalError('rejected pass moved incumbent')
  else:raise JournalError('invalid decision')
  head=r['record_sha256']
 return head,best,m,naccept,seen

def _read(db,lineage,source,*,full_proof=False):
 h=digest(source);job=db.execute('SELECT source,semantics,best,head,n FROM jobs WHERE lineage=?',(lineage,)).fetchone()
 if job is None:raise JournalError('checkpoint lineage missing')
 loaded={}
 def get_artifact(hash):
  if hash not in loaded:loaded[hash]=_load(db,hash)
  return loaded[hash]
 if job[0]!=h or job[1]!=digest(semantics_identity())or get_artifact(h)!=source:raise JournalError('source/semantics identity mismatch')
 records=[]
 for seq,inp,key,s in db.execute('SELECT seq,input,attempt_key,record FROM attempts WHERE lineage=? ORDER BY seq',(lineage,)):
  try:r=json.loads(s)
  except json.JSONDecodeError as e:raise JournalError('malformed journal JSON')from e
  if canonical(r).decode()!=s or (seq,inp,key)!=(r.get('seq'),r.get('input_sha256'),r.get('attempt_key')):raise JournalError('journal SQL index mismatch')
  records.append(r)
 head,best,m,na,seen=_chain(source,records,lineage)
 if (job[2],job[3],job[4])!=(best,head,len(records)):raise JournalError('job head mismatch')
 # Verify retained artifacts for every candidate (accepted or rejected);
 # accepted proof is replayed with full_proof, and final original→best always.
 for r in records:
  ch=r['candidate_sha256']
  if ch is not None:
   a=get_artifact(ch)
   if metric(a)!=r['candidate_metric']:raise JournalError('candidate metric mismatch')
   if full_proof and r['decision']=='accepted':
    old=get_artifact(r['input_sha256'])
    if verify(old,a,limits=r['proof_limits'])!=r['proof']:raise JournalError('accepted proof replay mismatch')
 final=get_artifact(best)
 if metric(final)!=m:raise JournalError('incumbent metric mismatch')
 if best!=h:verify(source,final)
 return records,head,final,m,na,seen

def _blocked(records,bh,registry,limits):
 keys={_pass_key(pm,limits)for pm in registry}
 return [{'pass':r['pass']['name'],'reason':r['reason']}for r in records if r['input_sha256']==bh and r['attempt_key']in keys and r['reason'] not in ('no_strict_pareto','strict_pareto_exact')]

def _receipt(source,lineage,records,head,best,m,na,registry,limits,state):
 seen={(r['input_sha256'],r['attempt_key'])for r in records};bh=digest(best);pending=[_pass_key(pm,limits)for pm in registry if (bh,_pass_key(pm,limits))not in seen]
 return {'version':SCHEMA,'passed':True,'source_sha256':digest(source),'lineage':lineage,'best_sha256':digest(best),'best_metric':m,'source_metric':metric(source),'state':state,'cursor':len(records),'accepted':na,'rejected':len(records)-na,'records':records,'chain_head':head,'semantics':semantics_identity(),'engine_identity':_engine(registry),'registry':registry,'proof_limits':limits,'pending_passes':pending,'blocked_passes':_blocked(records,bh,registry,limits),'scope':'exact classical ANF at opaque barriers, strict monotonic gate/CCX Pareto; completed attempt keyed by incumbent and pass identity; no general quantum minimality claim'}

def run(circuit,db_path,*,max_new_passes=64,max_rounds=16,max_seconds=None,registry=None,proof_limits=None):
 validate(circuit);limits=_limits(proof_limits);r,manifest=_registry(registry)
 if type(max_new_passes)is not int or not 0<=max_new_passes<=10_000 or type(max_rounds)is not int or not 0<=max_rounds<=10_000 or(max_seconds is not None and(type(max_seconds)not in (int,float)or not 0<=max_seconds<=86400)):raise JournalError('invalid optimization budget')
 source=json.loads(canonical(circuit));sh=digest(source);lineage=_lineage(sh);db=_connect(db_path);t0=time.monotonic();made=0;cache=None
 try:
  while True:
   db.execute('BEGIN IMMEDIATE')
   try:
    job=db.execute('SELECT head,n FROM jobs WHERE lineage=?',(lineage,)).fetchone()
    if job is None:
     _artifact(db,source);db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?)',(lineage,sh,digest(semantics_identity()),sh,_anchor(lineage),0));job=(_anchor(lineage),0)
    if cache is None or (cache[1],len(cache[0]))!=job:cache=_read(db,lineage,source)
    records,head,best,m,na,seen=cache;bh=digest(best)
    eligible=[(p,pm,_pass_key(pm,limits))for p,pm in zip(r,manifest)if(bh,_pass_key(pm,limits))not in seen]
    if not eligible:
     state='budget'if _blocked(records,bh,manifest,limits)else 'converged'
    elif na>=max_rounds:state='budget'
    elif made>=max_new_passes or(max_seconds is not None and time.monotonic()-t0>=max_seconds):state='paused'
    else:state=None
    if state is not None:
     result={'circuit':best,'receipt':_receipt(source,lineage,records,head,best,m,na,manifest,limits,state)};db.commit();return result
    p,pm,key=eligible[0];candidate=None;cm=None;ch=None;proof=None;decision='rejected';reason='pass_refused'
    try:
     # Deep copy passed to locally trusted pass: source/incumbent cannot mutate.
     proposal=p.transform(json.loads(canonical(best)))
     if type(proposal)is dict and 'circuit'in proposal:proposal=proposal['circuit']
     validate(proposal,max_gates=limits['max_gates'],max_qubits=limits['max_qubits']);candidate=proposal
     cm=metric(candidate);ch=_artifact(db,candidate)
     if not strict_pareto(m,cm):reason='no_strict_pareto'
     else:
      try:
       proof=verify(best,candidate,limits=limits);decision='accepted';reason='strict_pareto_exact'
      except ProofRefusal as e:
       reason='proof_budget_refused'if 'cap'in str(e)else 'proof_semantics_refused';proof=None
    except (ProofRefusal,ValueError,TypeError,AssertionError,RuntimeError)as e:
     # Never convert journal corruption into an ordinary pass rejection.
     if isinstance(e,JournalError):raise
     decision='rejected';reason='pass_refused';proof=None
    if decision=='accepted':ob,om=ch,cm
    else:ob,om=bh,m
    rec={'seq':len(records)+1,'prior_head':head,'input_sha256':bh,'input_metric':m,'pass':pm,'attempt_key':key,'proof_limits':limits,'candidate_sha256':ch,'candidate_metric':cm,'decision':decision,'reason':reason,'proof':proof,'output_sha256':ob,'output_metric':om}
    rec['record_sha256']=digest(rec)
    db.execute('INSERT INTO attempts VALUES (?,?,?,?,?)',(lineage,rec['seq'],bh,key,canonical(rec).decode()))
    if db.execute('UPDATE jobs SET best=?,head=?,n=? WHERE lineage=? AND head=? AND n=?',(ob,rec['record_sha256'],rec['seq'],lineage,head,len(records))).rowcount!=1:raise JournalError('stale checkpoint cursor')
    db.commit();records=records+[rec];seen=seen|{(bh,key)}
    cache=(records,rec['record_sha256'],candidate if decision=='accepted'else best,om,na+(decision=='accepted'),seen);made+=1
   except BaseException:
    db.rollback();raise
 finally:db.close()

def adopt(source,candidate,prior_receipt,db_path,*,proof_limits=None):
 """Import a verified previous incumbent without rerunning its compiler.
 Both supplied R2 canonical pins are mandatory; prior receipt content is
 bound in the event manifest. Independent full live ANF is required."""
 validate(source);validate(candidate);limits=_limits(proof_limits)
 sh=digest(source);ch=digest(candidate);lineage=_lineage(sh)
 if type(prior_receipt)is not dict or prior_receipt.get('passed')is not True or prior_receipt.get('source_sha256')!=sh or prior_receipt.get('v3_sha256')!=ch:raise JournalError('prior R2 receipt source/candidate pin mismatch')
 pm={'name':'adopt_verified_R2','version':'1','prior_receipt_sha256':digest(prior_receipt),'source_sha256':sh,'candidate_sha256':ch,'semantics':semantics_identity()}
 pm['fingerprint']=digest(pm);key=_pass_key(pm,limits)
 db=_connect(db_path)
 try:
  db.execute('BEGIN IMMEDIATE')
  if db.execute('SELECT 1 FROM jobs WHERE lineage=?',(lineage,)).fetchone()is None:
   _artifact(db,source);db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?)',(lineage,sh,digest(semantics_identity()),sh,_anchor(lineage),0))
  records,head,best,m,na,seen=_read(db,lineage,source);bh=digest(best)
  if bh==ch:db.commit();return {'adopted':False,'already_incumbent':True,'best_sha256':bh,'cursor':len(records)}
  if not strict_pareto(m,metric(candidate)):raise JournalError('adoption is not strict Pareto against incumbent')
  proof=verify(best,candidate,limits=limits);cm=metric(candidate);_artifact(db,candidate)
  rec={'seq':len(records)+1,'prior_head':head,'input_sha256':bh,'input_metric':m,'pass':pm,'attempt_key':key,'proof_limits':limits,'candidate_sha256':ch,'candidate_metric':cm,'decision':'accepted','reason':'strict_pareto_exact','proof':proof,'output_sha256':ch,'output_metric':cm}
  rec['record_sha256']=digest(rec)
  db.execute('INSERT INTO attempts VALUES (?,?,?,?,?)',(lineage,rec['seq'],bh,key,canonical(rec).decode()))
  if db.execute('UPDATE jobs SET best=?,head=?,n=? WHERE lineage=? AND head=? AND n=?',(ch,rec['record_sha256'],rec['seq'],lineage,head,len(records))).rowcount!=1:raise JournalError('stale adoption cursor')
  db.commit();return {'adopted':True,'already_incumbent':False,'best_sha256':ch,'cursor':rec['seq'],'record':rec}
 except BaseException:db.rollback();raise
 finally:db.close()

def verify_selection(source,candidate,receipt,*,db_path=None,registry=None):
 try:
  validate(source);validate(candidate)
  if type(receipt)is not dict or receipt.get('version')!=SCHEMA or receipt.get('passed')is not True or receipt.get('source_sha256')!=digest(source)or receipt.get('best_sha256')!=digest(candidate)or receipt.get('semantics')!=semantics_identity()or receipt.get('lineage')!=_lineage(digest(source)):return False
  _,manifest=_registry(registry)
  if receipt.get('registry')!=manifest or receipt.get('engine_identity')!=_engine(manifest):return False
  head,best,m,na,seen=_chain(source,receipt['records'],receipt['lineage'])
  if (head,best,m,na,len(receipt['records'])-na,len(receipt['records']))!=(receipt.get('chain_head'),digest(candidate),metric(candidate),receipt.get('accepted'),receipt.get('rejected'),receipt.get('cursor'))or receipt.get('best_metric')!=m or receipt.get('source_metric')!=metric(source):return False
  if receipt.get('state')not in ('converged','paused','budget'):return False
  limits=_limits(receipt.get('proof_limits'));keys={_pass_key(pm,limits)for pm in manifest};pending=[_pass_key(pm,limits)for pm in manifest if(best,_pass_key(pm,limits))not in seen]
  if receipt.get('pending_passes')!=pending:return False
  blocked=_blocked(receipt['records'],best,manifest,limits)
  if receipt.get('blocked_passes')!=blocked:return False
  if receipt['state']=='converged'and(pending or blocked):return False
  verify(source,candidate)
  if db_path is not None:
   if not Path(db_path).is_file():return False
   db=_connect(db_path)
   try:
    db.execute('BEGIN')
    rows,h,c,mm,n,_=_read(db,receipt['lineage'],source,full_proof=True)
    if rows!=receipt['records']or h!=head or c!=candidate:return False
   finally:db.close()
  return True
 except (ValueError,KeyError,TypeError,AttributeError,sqlite3.DatabaseError):return False

def main():
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--db',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--max-new-passes',type=int,default=64);p.add_argument('--max-rounds',type=int,default=16);p.add_argument('--max-seconds',type=float);a=p.parse_args()
 raw=gzip.open(a.input,'rb').read()if a.input.suffix=='.gz'else a.input.read_bytes();c=json.loads(raw)
 result=run(c,a.db,max_new_passes=a.max_new_passes,max_rounds=a.max_rounds,max_seconds=a.max_seconds)
 assert verify_selection(c,result['circuit'],result['receipt'])
 a.output.parent.mkdir(exist_ok=True,parents=True);tmp=a.output.with_suffix(a.output.suffix+'.tmp')
 with tmp.open('wb')as f:f.write(canonical(result));f.flush();__import__('os').fsync(f.fileno())
 tmp.replace(a.output)
 print(json.dumps({k:v for k,v in result['receipt'].items()if k!='records'},indent=2))
if __name__=='__main__':main()
