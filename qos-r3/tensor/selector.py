"""Scoped proof-carrying tensor chart checkpoint. No raw samples or new sampling."""
from __future__ import annotations
from pathlib import Path
import contextlib,hashlib,itertools,json,os,tempfile
ROOT=Path(__file__).resolve().parents[2]
class Refusal(ValueError):pass
def require(v,msg):
 if not v:raise Refusal(msg)
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def parse(p):
 def pairs(items):
  x={}
  for k,v in items:require(k not in x,'duplicate JSON member');x[k]=v
  return x
 return json.loads(p.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Refusal('nonfinite JSON')))
PINS={
 'r2':('qos-r2/tensor/receipt-rank2.json','914cab41e5f8b49667c85374d875dffdcd0b542262cd8bc49a9d9d4597e453c0'),
 'r1_100k':('qos100k/tensor/benchmark-100k.json','f66559b31555f9765147e3b8e950d06b60ca3894509536e708de358e41a6aeac'),
 'r1_10m':('qos100k/tensor/large10m/receipt-10m.json','5a315dc664c64b05c89ab46ccdea0edb62541b4c60ec40e502862c6af72b95f9'),
 'audit_100k':('qos100k/audit/tensor-large-independent.json','cf1f1ef04ee9b557bc34fa5d57a024564c8812b666063f2e5688bf85bc15e631'),
 'audit_10m':('qos100k/audit/tensor10m-independent.json','99c90f201d90fc05bdb1d4d8303798565776dc9e4174181c3d737d551113dbc5')}
def pinned(path,h):
 p=ROOT/path;require(p.is_file()and sha(p)==h,'pinned evidence/source changed: '+str(path));return p
def evidence(k):return parse(pinned(*PINS[k]))
def nested_sources(d,base,key):
 require(type(d[key])is dict and bool(d[key]),'source list missing')
 for name,h in d[key].items():
  p=Path(name);require(not p.is_absolute()and '..'not in p.parts,'bad source path');pinned(base/p,h)
def descriptor(width,mode,representation='mpo4'):
 n=width;return dict(version='qos.tensor.chart.v1',width=n,initial='zero',noise='none',topology='disjoint_consecutive_CCX_triples_and_all_adjacent_CZ_path',stages=['all_H','T_on_triple_target','CCX_disjoint_triples','CZ_adjacent','H_'+mode],terminal='full_Z_ordered',mode=mode,representation=representation,scope='state_preparation_and_terminal_distribution')
def validate(d):
 require(type(d)is dict and type(d.get('width'))is int,'descriptor type')
 n=d['width'];mode=d.get('mode');r=d.get('representation')
 require((n,mode)in((100000,'none'),(100000,'single'),(10000000,'all')),'unsupported width/mode')
 require(r in ('mpo4','rank2'),'unsupported representation')
 require(canon(d)==canon(descriptor(n,mode,r)),'unknown topology or descriptor field')
 return d
def semantic(d):return digest({k:v for k,v in validate(d).items()if k!='representation'})
def metrics(d):
 validate(d);n=d['width'];m=d['mode'];r=d['representation'];h={'none':0,'single':1,'all':n//3}[m]
 return dict(max_bond=2 if r=='rank2' else 4,source_CCX=n//3,source_T=n//3,source_gates=2*n+2*(n//3)-1+h,logical_tensor_bytes=(4*n-4)*64 if r=='rank2' else (68265856 if n==100000 else 6826665856))
# Separate local ring coordinates over Z[zeta8]/(zeta8^4+1). Checker does
# not import compiler, its arithmetic, or prior verifier.
Z=(0,0,0,0);ONE=(1,0,0,0);SQ=(0,1,0,-1)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sc(a,k):return tuple(k*x for x in a)
def mul(a,b):
 z=[0]*4
 for i,x in enumerate(a):
  for j,y in enumerate(b):
   k=i+j;z[k%4]+=x*y*(-1 if k>=4 else 1)
 return tuple(z)
def phase(k):
 k%=8;z=[0]*4;z[k%4]=(-1 if k>=4 else 1);return tuple(z)
def poly(x):
 a,b,c,d=x;return (a,b+d,c,d-b)
def total(xs):
 z=Z
 for x in xs:z=add(z,x)
 return z
def local_proof(bank):
 ts=bank['tensors'];a,ai,b,c,ch,tail=bank['layout']
 require(len(ts)==7 and [ts[i]['e']for i in(a,ai,b,c,ch,tail)]==[1,1,1,1,2,1],'tensor denominator mismatch')
 def entry(i,l,s,r):return poly(ts[i]['entries'][l][s][r])
 def contract(ix,left,bits,right):
  v=[ONE if i==left else Z for i in range(ts[ix[0]]['dl'])]
  for i,s in zip(ix,bits):v=[total(mul(v[j],entry(i,j,s,k))for j in range(len(v)))for k in range(ts[i]['dr'])]
  return v[right]
 require([(ts[i]['dl'],ts[i]['dr'])for i in (a,ai,b,c,ch,tail)]==[(1,2),(2,2),(2,2),(2,2),(2,2),(2,1)],'chart shape mismatch')
 checks=0;q=mul(SQ,mul(SQ,SQ))
 for first in (a,ai):
  for left,s,t,u,right in itertools.product(range(ts[first]['dl']),range(2),range(2),range(2),range(2)):
   want=mul(q,phase((u^(s*t))+4*(left*s+s*t+t*u)))if right==u else Z
   require(contract([first,b,c],left,[s,t,u],right)==want,'fused source amplitude mismatch')
   old=add(contract([first,b,c],left,[s,t,0],right),sc(contract([first,b,c],left,[s,t,1],right),-1 if u else 1))
   require(contract([first,b,ch],left,[s,t,u],right)==mul(SQ,old),'final H mismatch');checks+=2
 for left,s in itertools.product(range(2),repeat=2):
  require(entry(tail,left,s,0)==mul(SQ,phase(4*left*s)),'tail mismatch');checks+=1
 return checks
def cross_evidence(d):
 """Compare source and candidate receipts, re-run local exact basis identities."""
 validate(d);n=d['width'];m=d['mode'];r2=evidence('r2');r1=evidence('r1_100k'if n==100000 else'r1_10m')
 audit=evidence('audit_100k'if n==100000 else'audit_10m')
 require(r2['passed'] is True and r1['passed']is True and audit['passed']is True,'unpassed evidence')
 require(r2['minimum_max_bond']==2 and r2['independent']['passed']is True and r2['archived100k']['passed']is True,'rank2 evidence missing')
 nested_sources(r2,Path('qos-r2/tensor'),'source_hashes')
 nested_sources(r2,Path('qos100k/tensor'),'frozen_source_hashes')
 pinned('qos100k/audit/tensor10m_audit.py',r2['frozen_independent_oracle_sha256'])
 if n==10000000:
  for x in r1['sources']:pinned(Path('qos100k/tensor/large10m')/x['path'],x['sha256'])
  transcript=r2['independent']['transcripts'][0];old=r1['measurement_artifact']['sha256']
  require(transcript['width']==n and transcript['mode']==m and transcript['actual_bytes_verified']==n and transcript['nonuniform']==n//3 and r2['source_gates_unchanged']==metrics(d)['source_gates'] and r2['new_rank2']['CUTS']['entangled']==n-1 and r1['actual']['CUTS']['entangled']==n-1,'10M counts mismatch')
  require(r2['raw_10m_measurement_sha256']==old==audit['sha256']==transcript['measurement_sha256'],'10M transcript mismatch')
 else:
  pinned('qos100k/tensor/exact_mps.py',audit['backend_source_sha256']);pinned('qos100k/tensor/benchmark_100k.py',audit['benchmark_source_sha256'])
  transcript=next(x for x in r2['archived100k']['transcripts']if x['mode']==m)
  old=r1['measurement_sha256']if m=='none'else r1['interference_test']['measurement_sha256']
  require(audit['receipt_sha256']==PINS['r1_100k'][1] and audit['uniform_transcript_sha256'if m=='none'else'interference_transcript_sha256']==old,'100k independent receipt mismatch')
  require(transcript['width']==n and transcript['baseline_match']is True and transcript['measurement_sha256']==old and r1['entangled_contiguous_cuts']==n-1,'100k transcript mismatch')
 checks=local_proof(parse(ROOT/'qos-r2/tensor/template-bank.json'))
 require(checks==r2['independent']['local_fused_block_basis_checks']==100,'local identity count mismatch')
 return dict(local_basis_identities=checks,archived_measurement_sha256=old,source_binding={k:v[1]for k,v in PINS.items()},archived_only=True,actual_new_sample_count=0)
PASSES={'tensor.rank2.v1':('mpo4','rank2'),'tensor.bond1.obstruction.v1':('rank2','forbidden_bond1')}
def fingerprint(name):
 require(name in PASSES,'unknown pass')
 return digest(dict(name=name,rule=list(PASSES[name]),checker=sha(Path(__file__)),pins=PINS))
def derive(d,name):
 validate(d);require(name in PASSES,'unknown pass')
 before,after=PASSES[name]
 if d['representation']!=before:return dict(decision='inapplicable',candidate=None,proof=None)
 proof=cross_evidence(d)
 if name=='tensor.rank2.v1':
  c=descriptor(d['width'],d['mode'],after);require(semantic(c)==semantic(d)and metrics(c)['max_bond']<metrics(d)['max_bond'],'not improvement')
  return dict(decision='admit',candidate=c,proof=proof)
 # First bipartition amplitude minor with right-side b=0,1 and c=other bits=0.
 # Before final local H, entries [1,1;1,-ζ] up to scalar. Final H operations
 # are entirely on right side of this cut, so rank is unchanged.
 entries=[ONE,ONE,ONE,sc(phase(1),-1)]
 determinant=add(mul(entries[0],entries[3]),sc(mul(entries[1],entries[2]),-1))
 require(determinant!=Z,'rank-one obstruction failed')
 proof.update(minor_entries=[list(x)for x in entries],determinant=list(determinant),lower_bound=2,scope='first contiguous cut; right-local final H preserves rank; max-bond lower bound, not general compiler or memory lower bound')
 return dict(decision='reject_proven_bond_lower_bound',candidate=None,proof=proof)
def sealed(r):return dict(r,hash=digest(r))
def atomic(p,d):
 p.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=p.name+'.',dir=p.parent)
 try:
  with os.fdopen(fd,'wb')as f:f.write(canon(d));f.flush();os.fsync(f.fileno())
  os.replace(tmp,p)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
class Checkpoint:
 def __init__(self,path,initial):
  self.path=Path(path);self.initial=validate(initial);require(initial['representation']=='mpo4','must bind frozen R1 origin')
  with self.lock():
   cross_evidence(initial)
   if not self.path.exists():
    b=self.base();atomic(self.path,dict(base=b,events=[],head=b['hash']))
   self.replay()
 def base(self):return sealed(dict(version='qos.tensor.checkpoint.v1',initial=self.initial,semantic=semantic(self.initial),policy='minimum_max_bond',checker_sha256=sha(Path(__file__)),pins=PINS))
 @contextlib.contextmanager
 def lock(self):
  self.path.parent.mkdir(parents=True,exist_ok=True)
  with open(str(self.path)+'.lock','a+b')as f:
   if os.name=='nt':
    import msvcrt
    if f.tell()==0:f.write(b'0');f.flush()
    f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
    try:yield
    finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
   else:
    import fcntl
    fcntl.flock(f,fcntl.LOCK_EX);yield
 def replay(self):
  d=parse(self.path);require(set(d)=={'base','events','head'}and type(d['events'])is list,'checkpoint schema')
  b=self.base();require(canon(d['base'])==canon(b),'base identity changed')
  now=self.initial;head=b['hash'];seen={}
  for i,event in enumerate(d['events']):
   name=event['pass'];fp=fingerprint(name);key=digest(dict(incumbent=digest(now),pass_fingerprint=fp))
   require(key not in seen,'duplicate attempt')
   result=derive(now,name);expected=sealed(dict(seq=i,parent=head,incumbent=digest(now),pass_fingerprint=fp,attempt_key=key,**{'pass':name},result=result))
   require(canon(expected)==canon(event),'record/proof changed')
   seen[key]=result;head=event['hash']
   if result['decision']=='admit':now=result['candidate']
  require(d['head']==head,'head mismatch')
  return d,now,seen
 def attempt(self,name):
  with self.lock():
   d,now,seen=self.replay();fp=fingerprint(name);key=digest(dict(incumbent=digest(now),pass_fingerprint=fp))
   if key in seen:return dict(reused=True,skipped=True,attempt_key=key,result=seen[key],incumbent=now,events=len(d['events']))
   result=derive(now,name);event=sealed(dict(seq=len(d['events']),parent=d['head'],incumbent=digest(now),pass_fingerprint=fp,attempt_key=key,**{'pass':name},result=result))
   d['events'].append(event);d['head']=event['hash'];atomic(self.path,d)
   _,new,_=self.replay();return dict(reused=False,skipped=False,attempt_key=key,result=result,incumbent=new,events=len(d['events']))
 def status(self):
  with self.lock():
   d,now,_=self.replay();return dict(incumbent=now,metrics=metrics(now),semantic=semantic(now),events=len(d['events']),head=d['head'],new_samples=0)
