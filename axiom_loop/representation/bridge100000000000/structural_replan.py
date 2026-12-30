"""Exact finite structural replan, content-addressed local proof reuse; no external dependency."""
from fractions import Fraction as F
from itertools import product
from math import prod
from collections import Counter
import json,hashlib
DOMAINS=('boolean','counting','probability','rational','amplitude','minplus')
CAP=4096
MAXWORK=2_000_000
class Refused(ValueError):pass
def need(c,m):
 if not c:raise Refused(m)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def scalar(x):
 need(type(x)in (int,str) and not (type(x)is str and len(x)>256),'exact rational required')
 try:q=F(x)
 except Exception:raise Refused('invalid exact rational')
 need(q.numerator.bit_length()<=4096 and q.denominator.bit_length()<=4096,'scalar cap')
 return q
def parseval(k,x,leaf=False):
 if k=='boolean':need(type(x)is bool,'Boolean value required');return x
 if k=='counting':need(type(x)is int and 0<=x and x.bit_length()<=4096,'nonnegative bounded count');return x
 if k=='minplus':return None if x=='inf'else scalar(x)
 if k=='amplitude':need(type(x)is list and len(x)==2,'Q(i) pair required');return scalar(x[0]),scalar(x[1])
 q=scalar(x)
 if k=='probability':need(q>=0 and (not leaf or q<=1),'invalid probability potential')
 return q
def enc(k,x):
 for a in (x if k=='amplitude'else (x,)):
  if isinstance(a,F):need(a.numerator.bit_length()<=4096 and a.denominator.bit_length()<=4096,'output scalar cap')
  elif type(a)is int:need(a.bit_length()<=4096,'output count cap')
 if k in ('boolean','counting'):return x
 if k=='amplitude':return [str(x[0]),str(x[1])]
 if k=='minplus'and x is None:return 'inf'
 return str(x)
def zero(k):return False if k=='boolean'else None if k=='minplus'else (F(0),F(0))if k=='amplitude'else 0 if k=='counting'else F(0)
def one(k):return True if k=='boolean'else (F(1),F(0))if k=='amplitude'else F(0)if k=='minplus'else 1 if k=='counting'else F(1)
def add(k,a,b):
 if k=='boolean':return a or b
 if k=='minplus':return b if a is None else a if b is None else min(a,b)
 if k=='amplitude':return a[0]+b[0],a[1]+b[1]
 return a+b
def mul(k,a,b):
 if k=='boolean':return a and b
 if k=='minplus':return None if a is None or b is None else a+b
 if k=='amplitude':return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]
 return a*b
def parse(spec):
 need(type(spec)is dict and set(spec)=={'semiring','variables','factors','keep','normalize'},'invalid spec fields')
 k=spec['semiring'];need(k in DOMAINS,'unknown semiring')
 d=spec['variables'];need(type(d)is dict and len(d)<=128 and all(type(v)is str and v and type(n)is int and 1<=n<=16 for v,n in d.items()),'invalid variables')
 d=dict(sorted(d.items()));keep=spec['keep'];need(type(keep)is list and all(type(v)is str and v in d for v in keep)and len(set(keep))==len(keep),'invalid retained axes')
 norm=spec['normalize'];need(type(norm)is bool and (not norm or k=='probability'),'invalid normalization')
 fs=spec['factors'];need(type(fs)is list and len(fs)<=512,'factor count limit')
 out=[]
 for f in fs:
  need(type(f)is dict and set(f)=={'scope','values'},'invalid factor')
  s=f['scope'];v=f['values'];need(type(s)is list and all(type(x)is str and x in d for x in s)and len(set(s))==len(s),'invalid factor axes')
  n=prod(d[x]for x in s);need(n<=CAP and type(v)is list and len(v)==n,'factor shape/cap')
  out.append((tuple(s),tuple(parseval(k,x,True)for x in v)))
 return k,d,tuple(keep),norm,out
def table(k,f):return {'scope':list(f[0]),'values':[enc(k,x)for x in f[1]]}
def rawtable(k,t):return tuple(t['scope']),tuple(parseval(k,x)for x in t['values'])
def axes_order(d,keep,order):
 rest=[v for v in d if v not in keep];a=rest if order is None else order
 need(type(a)is list and len(a)==len(rest)and all(type(x)is str for x in a)and set(a)==set(rest),'elimination order not a hidden-axis permutation');return list(a)
def offset(s,e,d):
 n=0
 for x in s:n=n*d[x]+e[x]
 return n
def prod_direct(k,vs):
 if k=='boolean':return all(vs)
 if k=='minplus':return None if any(v is None for v in vs)else sum(vs,F(0))
 if k=='amplitude':
  r,i=F(1),F(0)
  for a,b in vs:r,i=r*a-i*b,r*b+i*a
  return r,i
 return prod(vs,start=1 if k=='counting'else F(1))
def sum_direct(k,vs):
 if k=='boolean':return any(vs)
 if k=='minplus':return min((x for x in vs if x is not None),default=None)
 if k=='amplitude':return sum((x[0]for x in vs),F(0)),sum((x[1]for x in vs),F(0))
 return sum(vs,0 if k=='counting'else F(0))
def producer(k,d,fs,axes,v):
 vals=[]
 for x in product(*(range(d[a])for a in axes)):
  e=dict(zip(axes,x));s=zero(k)
  for z in range(d[v])if v is not None else (None,):
   if v is not None:e[v]=z
   p=one(k)
   for f in fs:p=mul(k,p,f[1][offset(f[0],e,d)])
   s=add(k,s,p)
  vals.append(s)
 return tuple(axes),tuple(vals)
def checker(k,d,fs,axes,v):
 names=tuple(axes)+((v,)if v is not None else ());pos={a:i for i,a in enumerate(names)}
 maps=[[(pos[a],prod(d[b]for b in f[0][j+1:]))for j,a in enumerate(f[0])]for f in fs]
 buckets=[[]for _ in range(prod(d[a]for a in axes))]
 for x in product(*(range(d[a])for a in names)):
  vs=[f[1][sum(x[j]*n for j,n in m)]for f,m in zip(fs,maps)]
  i=sum(x[j]*prod(d[a]for a in axes[j+1:])for j in range(len(axes)));buckets[i].append(prod_direct(k,vs))
 return tuple(axes),tuple(sum_direct(k,b)for b in buckets)
def signature(k,d,fs,axes,v):
 # Exact canonical literal content, not a hash-only cache key. Multiplicity retained.
 union=sorted(set(axes)|({v}if v is not None else set())|set().union(*(set(f[0])for f in fs)))
 return canon({'semiring':k,'domains':{x:d[x]for x in union},'eliminate':v,'output_axes':axes,'dependency_tables':sorted(canon(table(k,f))for f in fs)})
def output(k,d,keep,norm,f):
 vals=list(f[1])
 if norm:
  z=sum(vals,F(0));need(z>0,'zero probability partition');vals=[x/z for x in vals]
 return {'semiring':k,'axes':list(keep),'shape':[d[x]for x in keep],'values':[enc(k,x)for x in vals],'normalized':norm}
def build(spec,order=None,old=None,independent=False,cap=CAP):
 k,d,keep,norm,fs=parse(spec);order=axes_order(d,keep,order);need(type(cap)is int and 1<=cap<=CAP,'invalid cap')
 live={i:f for i,f in enumerate(fs)};n0=len(fs);nodes=[];freshwork=work=0;reuse=0;old=old or {};fn=checker if independent else producer
 for j,v in enumerate(order+[None]):
  take=sorted(i for i,f in live.items()if v is None or v in f[0]);bucket=[live.pop(i)for i in take]
  axes=list(keep)if v is None else [x for x in d if x!=v and any(x in f[0]for f in bucket)]
  n=prod(d[x]for x in axes)*(d[v]if v is not None else 1);need(n<=cap,'local scope cap')
  w=n*(len(bucket)+1);freshwork+=w;need(freshwork<=MAXWORK,'local work cap')
  sig=signature(k,d,bucket,axes,v);idx=n0+j
  if sig in old:
   oldid,t=old[sig];need(t['scope']==axes,'old scope mismatch');f=rawtable(k,t);reuse+=1
  else:
   oldid=None;f=fn(k,d,bucket,axes,v);t=table(k,f);work+=w
  nodes.append({'id':idx,'eliminate':v,'take':take,'signature':sig,'table':t,'reused_old_id':oldid,'local_assignments':n,'local_work':w})
  if v is not None:live[idx]=f
 return {'schema':'finite-structural-replan/v1','spec_sha256':digest(spec),'order':order,'cap':cap,'nodes':nodes,'output':output(k,d,keep,norm,f),'metrics':{'nodes':len(nodes),'reused':reuse,'rebuilt':len(nodes)-reuse,'fresh_work':freshwork,'rebuilt_work':work}}
def prepare(spec,order=None,cap=CAP):
 p=build(spec,order,cap=cap);q=build(spec,p['order'],independent=True,cap=cap);need(p==q and digest(p)==digest(q),'baseline independent proof failed')
 return {'spec':spec,'proof':p,'cache_sha256':digest({'spec':spec,'proof':p})}
def validate(cache):
 try:
  need(type(cache)is dict and set(cache)=={'spec','proof','cache_sha256'},'bad cache schema')
  s,p=cache['spec'],cache['proof'];need(cache['cache_sha256']==digest({'spec':s,'proof':p}),'stale cache binding')
  q=build(s,p['order'],independent=True,cap=p['cap']);need(type(p)is dict and p==q and digest(p)==digest(q),'invalid baseline proof')
  return True
 except (Refused,TypeError,KeyError,ValueError,OverflowError):return False
def patch(cache,tx):
 s=cache['spec'];need(type(tx)is dict and set(tx)=={'expected_cache_sha256','ops','new_order'}and tx['expected_cache_sha256']==cache['cache_sha256'],'stale transaction')
 ops=tx['ops'];need(type(ops)is list and len(ops)<=64,'transaction limit')
 fs=s['factors'];edits={};ins={}
 for o in ops:
  need(type(o)is dict and o.get('kind')in ('replace','delete','insert'),'invalid structural op');kind=o['kind']
  if kind=='insert':
   need(set(o)=={'kind','position','factor'}and type(o['position'])is int and 0<=o['position']<=len(fs)and type(o['factor'])is dict,'invalid insertion');ins.setdefault(o['position'],[]).append(o['factor'])
  else:
   fields={'kind','index','expected_old_sha256'}|({'factor'}if kind=='replace'else set())
   need(set(o)==fields and type(o['index'])is int and 0<=o['index']<len(fs)and o['index']not in edits,'duplicate/invalid structural target')
   i=o['index'];need(o['expected_old_sha256']==digest(fs[i]),'stale factor content');need(kind=='delete' or type(o['factor'])is dict,'replacement factor required');edits[i]=o.get('factor')
 new=[]
 for i in range(len(fs)+1):
  new.extend(ins.get(i,[]))
  if i<len(fs):
   f=edits.get(i,fs[i])
   if f is not None:new.append(f)
 target={**s,'factors':new};k,d,keep,_,newfs=parse(target);order=axes_order(d,keep,tx['new_order']);_,_,_,_,oldfs=parse(s)
 need([table(k,f)for f in newfs]!=[table(k,f)for f in oldfs]or order!=cache['proof']['order'],'empty/no-op transaction')
 return target,order
def old_index(cache):
 # A validated proof has exact semantic bucket keys. Duplicate signatures must have equal table.
 out={}
 for n in cache['proof']['nodes']:
  s=n['signature'];t=n['table']
  if s in out:need(out[s][1]==t and digest(out[s][1])==digest(t),'inconsistent old signatures')
  else:out[s]=(n['id'],t)
 return out
def update(cache,tx):
 need(validate(cache),'invalid baseline');s,order=patch(cache,tx)
 return {'target_spec':s,'proof':build(s,order,old_index(cache),cap=cache['proof']['cap']),'base_cache_sha256':cache['cache_sha256'],'transaction_sha256':digest(tx)}
def verify_update(cache,tx,delta):
 try:
  need(validate(cache),'invalid baseline');s,order=patch(cache,tx);p=build(s,order,old_index(cache),True,cache['proof']['cap'])
  expected={'target_spec':s,'proof':p,'base_cache_sha256':cache['cache_sha256'],'transaction_sha256':digest(tx)}
  return type(delta)is dict and delta==expected and digest(delta)==digest(expected)
 except (Refused,TypeError,KeyError,ValueError,OverflowError):return False
def direct_oracle(spec):
 k,d,keep,norm,fs=parse(spec);need(prod(d.values())<=8192,'global oracle cap');axes=list(keep)+[v for v in d if v not in keep];b=[[]for _ in range(prod(d[x]for x in keep))]
 for x in product(*(range(d[a])for a in axes)):
  e=dict(zip(axes,x));terms=[f[1][offset(f[0],e,d)]for f in fs];b[offset(keep,e,d)].append(prod_direct(k,terms))
 return output(k,d,keep,norm,(keep,tuple(sum_direct(k,z)for z in b)))
def same_fresh_tables(a,b):
 return digest({'output':a['output'],'nodes':[(n['eliminate'],n['take'],n['table'])for n in a['nodes']]})==digest({'output':b['output'],'nodes':[(n['eliminate'],n['take'],n['table'])for n in b['nodes']]})

def commit(cache,tx,delta):
 need(verify_update(cache,tx,delta),'invalid structural transition')
 p={**delta['proof'],'nodes':[dict(n,reused_old_id=None)for n in delta['proof']['nodes']]}
 m=p['metrics'];p['metrics']={**m,'reused':0,'rebuilt':m['nodes'],'rebuilt_work':m['fresh_work']}
 s=delta['target_spec'];result={'spec':s,'proof':p,'cache_sha256':digest({'spec':s,'proof':p})};need(validate(result),'committed baseline proof failed');return result
