"""Atomic fixed-scope batch edit over the prior general finite six-semiring engine.
All edits are bound to same certified baseline; only complete final graph is evaluated.
"""
from pathlib import Path
from fractions import Fraction as F
import sys
P=Path(__file__).parent
sys.path.insert(0,str(P.parents[1]/'bridge1000000/engine'))
import incremental_trace as I
L=I.L;need=I.need;digest=I.digest;Refused=I.Refused
def patch(cache,batch):
 need(type(batch)is dict and set(batch)=={'expected_cache_sha256','edits'},'invalid batch schema')
 need(batch['expected_cache_sha256']==cache['cache_sha256'],'stale whole cache')
 edits=batch['edits'];need(type(edits)is list and 1<=len(edits)<=len(cache['spec']['factors']),'empty or oversized batch')
 spec=cache['spec'];new={**spec,'factors':list(spec['factors'])};ids=set()
 for e in edits:
  need(type(e)is dict and set(e)=={'factor','expected_old_sha256','values'},'bad edit schema')
  j=e['factor'];need(type(j)is int and 0<=j<len(new['factors'])and j not in ids,'duplicate or invalid factor')
  ids.add(j);h,_=I.patch_spec(spec,e);new['factors'][j]=h['factors'][j]
 # parse and validate all factors before any evaluation
 return new,L.parse(new),ids
def plan(nodes,ids):
 affected=set(ids);rebuilt=[];reused=[];work=full=0
 for n in nodes:
  w=n['local_assignments']*(len(n['deps'])+1);full+=w
  if affected.intersection(n['deps']):affected.add(n['id']);rebuilt.append(n['id']);work+=w
  else:reused.append(n['id'])
 return rebuilt,reused,{'rebuilt_nodes':len(rebuilt),'reused_nodes':len(reused),'fresh_nodes':len(nodes),'rebuilt_local_work':work,'fresh_local_work':full,'saved_local_work':full-work}
def apply_batch(cache,batch,local_cap=L.HARD_LOCAL):
 need(I.validate_cache(cache,local_cap),'invalid baseline cache')
 new,g,ids=patch(cache,batch);nodes=cache['nodes'];c=cache['certificate'];old=I.verified_tables(L.parse(cache['spec']),c)
 rebuilt,reused,metrics=plan(nodes,ids);affected=set(rebuilt)
 tables=I.factor_tables(g);hashes={i:digest(t)for i,t in tables.items()};ph=digest(nodes);steps=[];rs=[]
 for j,n in enumerate(nodes):
  k=n['id'];deps=n['deps'];v=n['eliminate'];axes=n['scope']
  if k in affected:
   vals=I.produce_local(g,[I.decode_table(g.kind,tables[d])for d in deps],axes,v)
   t=L.table(g.kind,L.Factor(tuple(axes),vals))
  else:t=old[k]
  r=I.receipt(ph,n,hashes,t)
  if k not in affected:need(r==cache['receipts'][j],'reused receipt differs')
  tables[k]=t;hashes[k]=digest(t);rs.append(r)
  if v is not None:steps.append({'eliminate':v,'take':deps,'give':k,'table':t,'local_assignments':n['local_assignments']})
 last=nodes[-1];raw=tables[last['id']];vals=list(I.decode_table(g.kind,raw).values)
 if g.normalize:
  z=sum(vals,F(0));need(z>0,'probability zero partition');vals=[x/z for x in vals]
 cert={**c,'spec_sha256':digest(new),'steps':steps,'final_take':last['deps'],'raw_final_table':raw,'final_local_assignments':last['local_assignments'],'output':L.foutput(g,vals)}
 return {'schema':'finite-atomic-batch/v1','base_cache_sha256':cache['cache_sha256'],'batch_sha256':digest(batch),'edited_spec_sha256':digest(new),'invalidated_nodes':rebuilt,'reused_nodes':reused,'receipts':rs,'certificate':cert,'metrics':metrics}
def verify_batch(cache,batch,delta,local_cap=L.HARD_LOCAL):
 try:
  need(I.validate_cache(cache,local_cap),'invalid baseline')
  new,g,ids=patch(cache,batch);nodes=cache['nodes'];need(type(delta)is dict and set(delta)=={'schema','base_cache_sha256','batch_sha256','edited_spec_sha256','invalidated_nodes','reused_nodes','receipts','certificate','metrics'},'bad delta schema')
  need(delta['schema']=='finite-atomic-batch/v1' and delta['base_cache_sha256']==cache['cache_sha256'] and delta['batch_sha256']==digest(batch)and delta['edited_spec_sha256']==digest(new),'binding mismatch')
  c=delta['certificate'];need(L.verify_certificate(new,c,local_cap),'full independent proof failed')
  need(digest(I.nodes_from_verified(g,c))==digest(nodes),'changed schedule')
  rs=I.receipts_from_verified(g,c,nodes);need(rs==delta['receipts'] and digest(rs)==digest(delta['receipts']),'receipt mismatch')
  rebuilt,reused,metrics=plan(nodes,ids)
  need(delta['invalidated_nodes']==rebuilt and delta['reused_nodes']==reused and delta['metrics']==metrics and digest([delta['invalidated_nodes'],delta['reused_nodes'],delta['metrics']])==digest([rebuilt,reused,metrics]),'incorrect dependency accounting')
  for j,n in enumerate(nodes):
   if n['id'] in reused:need(rs[j]==cache['receipts'][j] and digest(rs[j])==digest(cache['receipts'][j]),'reused changed')
  return True
 except (Refused,TypeError,KeyError,ValueError,OverflowError,IndexError):return False
def commit_batch(cache,batch,delta,local_cap=L.HARD_LOCAL):
 need(verify_batch(cache,batch,delta,local_cap),'batch verification refusal')
 new,g,ids=patch(cache,batch);c=delta['certificate'];nodes=cache['nodes'];rs=delta['receipts']
 return {'schema':'finite-incremental-semiring/v1','spec':new,'certificate':c,'nodes':nodes,'receipts':rs,'cache_sha256':I.cache_binding(new,c,nodes,rs)}
