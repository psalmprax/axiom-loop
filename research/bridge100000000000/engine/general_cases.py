"""Actual generic structural replan tests, independent full fresh and direct oracles."""
from structural_replan import *
from random import Random
from copy import deepcopy
from pathlib import Path
import json,time,hashlib
P=Path(__file__).parent
def bitval(k,b,s):
 if k=='boolean':return bool(b)
 if k=='counting':return 1+b
 if k=='probability':return str(F(1+b,2))
 if k=='rational':return str(F((-2 if s%3==0 else 2)if b else (-1 if s%2 else 1),2))
 if k=='amplitude':return [str(F((-1 if s%2 else 1)if b else 1,2)),str(F(1 if b else (-1 if s%3==0 else 0),2))]
 return 'inf'if b and s%4==0 else str(F(s%5+3 if b else s%5-2,2))
def analytical(k,i):
 v=[f'x{j}'for j in range(8)];d={x:2 for x in v+['y']};fs=[]
 for j in range(4):
  for f,scope in [(2*j,[v[2*j],v[2*j+1]]),(2*j+1,[v[2*j+1],'y'])]:
   fs.append({'scope':scope,'values':[bitval(k,(i>>(4*f+l))&1,4*f+l)for l in range(4)]})
 return {'semiring':k,'variables':d,'factors':fs,'keep':['y'],'normalize':k=='probability'},v
def analyt_tx(c):
 s=c['spec'];fs=s['factors']
 return {'expected_cache_sha256':c['cache_sha256'],'ops':[{'kind':'replace','index':1,'expected_old_sha256':digest(fs[1]),'factor':{'scope':['x1','x3'],'values':list(fs[1]['values'])}},{'kind':'delete','index':2,'expected_old_sha256':digest(fs[2])},{'kind':'insert','position':8,'factor':{'scope':['x2'],'values':fs[2]['values'][:2]}}],'new_order':c['proof']['order']}
def randomval(k,r,i):return bitval(k,r.randrange(2),i)
def generic(k,r,j):
 d={x:2 for x in 'abcd'};scopes=[['a','b'],['b','d'],['c','d'],['a','c'],['d']]
 fs=[{'scope':s,'values':[randomval(k,r,4*i+l)for l in range(2**len(s))]}for i,s in enumerate(scopes)]
 return {'semiring':k,'variables':d,'factors':fs,'keep':['d'],'normalize':k=='probability'},['a','b','c']
def generic_tx(c,k,r,j):
 s=c['spec'];fs=s['factors'];i=j%4;newscope=['b','c']if fs[i]['scope']!=['b','c']else ['a','d'];ops=[]
 if j%4==0:ops=[{'kind':'replace','index':i,'expected_old_sha256':digest(fs[i]),'factor':{'scope':newscope,'values':list(fs[i]['values'])}}]
 elif j%4==1:ops=[{'kind':'delete','index':i,'expected_old_sha256':digest(fs[i])},{'kind':'insert','position':len(fs),'factor':{'scope':['a'],'values':[randomval(k,r,0),randomval(k,r,1)]}}]
 elif j%4==2:ops=[{'kind':'insert','position':j%6,'factor':{'scope':['b','c'],'values':[randomval(k,r,l)for l in range(4)]}}]
 else:ops=[]
 order=['c','b','a']if j%3 or not ops else ['a','b','c']
 return {'expected_cache_sha256':c['cache_sha256'],'ops':ops,'new_order':order}
def check(c,tx):
 d=update(c,tx);assert verify_update(c,tx,d);fresh=build(d['target_spec'],d['proof']['order'],independent=True,cap=d['proof']['cap']);assert same_fresh_tables(d['proof'],fresh)
 assert d['proof']['output']==direct_oracle(d['target_spec']);return d
def run():
 rows=[];examples=[];seen=set();r=Random(513620);start=time.time();counts=Counter();metrics=Counter();by=Counter()
 for di,k in enumerate(DOMAINS):
  for j in range(900):
   family='analytical_family'if j<100 else 'varied_structure'if j<400 else 'hostile'if j<700 else 'composable'
   while True:
    if j<100:
     i=j*29999*1000+1;s,o=analytical(k,i);c=prepare(s,o);tx=analyt_tx(c)
    else:
     s,o=generic(k,r,j);c=prepare(s,o);tx=generic_tx(c,k,r,j)
    key=digest({'spec':s,'ops':tx['ops'],'new_order':tx['new_order']})
    if key not in seen:seen.add(key);break
   # Only actual distinct spec and structural ops counted; compare with native sample disjoint for analytical.
   row={'domain':k,'family':family,'input_sha256':key,'input':{'spec':s,'transaction':tx}}
   try:
    if family=='hostile':
     mode=j%6
     if mode in (0,1,2):
      bad=deepcopy(c)
      if mode==0:bad['proof']['nodes'][0]['signature']='forged'
      if mode==1:bad['proof']['nodes'][0]['table']['values']=[]
      if mode==2:bad['proof']['nodes'][0]['take']=[]
      bad['cache_sha256']=digest({'spec':bad['spec'],'proof':bad['proof']})
      assert not validate(bad)
      try:update(bad,tx)
      except Refused:pass
      else:raise AssertionError
      row.update(status='counterexample',control='forged_baseline')
     elif mode==3:
      bad=deepcopy(tx);bad['expected_cache_sha256']='0'*64
      try:update(c,bad)
      except Refused:pass
      else:raise AssertionError
      row.update(status='refused',control='stale_transaction')
     elif mode==4:
      bad=deepcopy(tx);bad['ops']=[{'kind':'replace','index':0,'expected_old_sha256':digest(s['factors'][0]),'factor':None}]
      try:update(c,bad)
      except Refused:pass
      else:raise AssertionError
      row.update(status='refused',control='invalid_replacement')
     else:
      d=check(c,tx);bad=deepcopy(d);bad['proof']['nodes'][0]['reused_old_id']=999;assert not verify_update(c,tx,bad)
      row.update(status='counterexample',control='forged_reuse_id')
    else:
     d=check(c,tx);m=d['proof']['metrics'];metrics.update(m)
     if family=='analytical_family':assert m['reused']>=5 and i%1000==1;row['analytical_parameter']=i
     if family=='composable':
      nextc=commit(c,tx,d);assert validate(nextc)
      # Independent second structural edit, using current version. Old tx must fail.
      s2=nextc['spec'];second={'expected_cache_sha256':nextc['cache_sha256'],'ops':[{'kind':'insert','position':0,'factor':{'scope':['d'],'values':[randomval(k,r,0),randomval(k,r,1)]}}],'new_order':['a','b','c']};d2=check(nextc,second)
      try:update(nextc,tx)
      except Refused:pass
      else:raise AssertionError
      row['second_exact']=True;row['second_output_sha256']=digest(d2['proof']['output'])
     row.update(status='pass',metrics=m,output_sha256=digest(d['proof']['output']))
     if j in (0,100,700):examples.append({'input':row['input'],'baseline':c,'delta':d})
   except Exception as e:row.update(status='failed',error=repr(e))
   rows.append(row);counts[row['status']]+=1;by[family]+=1
  print(k,dict(counts),time.time()-start,flush=True)
 assert len(rows)==len(seen)==5400
 (P/'general-cases.jsonl').write_text(''.join(json.dumps(x,separators=(',',':'))+'\n'for x in rows))
 (P/'general-examples.json').write_text(json.dumps(examples,separators=(',',':'))+'\n')
 summary={'actual_general_cases':len(rows),'unique_actual_inputs':len(seen),'statuses':dict(counts),'families':dict(by),'positive_metrics':dict(metrics),'analytical_family_disjoint_actual_samples':sum(x['family']=='analytical_family'and x['status']=='pass'for x in rows),'complete_examples':len(examples),'seconds':time.time()-start,'cases_sha256':hashlib.sha256((P/'general-cases.jsonl').read_bytes()).hexdigest()}
 (P/'general-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary,flush=True)
 assert not counts['failed']
if __name__=='__main__':run()
