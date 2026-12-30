"""One authoritative no-overlap, source-hash, strict Pareto, exact ANF gate."""
from pathlib import Path
import sys,json,hashlib,collections,argparse
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'tensor-refeed/native'))
from verify_tensor17 import poly
p=argparse.ArgumentParser();p.add_argument('--partial',action='store_true');p.add_argument('--output',default='merged-plan.json');a=p.parse_args()
m=json.load(open(R/'manifest.json'));h=m['source_sha256'];expected=list(range(100))
ranges=[range(0,17),range(17,25),range(34,51),list(range(25,34))+list(range(51,68)),range(68,84),range(84,100)]
def metric(o):
 c=collections.Counter(x[0] for x in o);return c[49],len(o),c[33]+3*c[34]
results=[];wins=[];unitstats=[];missing=[];ids=set()
for owner,us in enumerate(ranges):
 for u in us:
  f=R/f'worker{owner}'/f'unit-{u:03}.json'; ready=R/f'worker{owner}'/'ready'/f'unit-{u:03}.json'; f=ready if (ready.exists() and not (owner==3 and 51<=u<=67)) else f;inp=json.load(open(R/'input'/f'unit-{u:03}.json'));src={r['id']:r for r in inp['windows']}
  if not f.exists():missing.append(u);continue
  out=json.load(open(f));assert out['source_sha256']==h==inp['source_sha256'] and out['unit']==u
  observed={r['id']:r for r in out['windows']}
  if set(observed)!=set(src) or out.get('complete') is False or out.get('portfolio_complete') is False:missing.append(u);continue
  assert len(observed)==len(out['windows'])
  stats={'unit':u,'worker':owner,'windows':len(src),'wins':0,'saved_ops':0,'saved_cxeq':0,'saved_t':0}
  for i,s in src.items():
   r=observed[i];assert i not in ids and i%100==u;ids.add(i)
   assert r['input_digest']==s['input_digest'] and r['start']==s['start'] and r['end']==s['end']
   old=s['ops'];new=r.get('ops')
   mo=metric(old)
   assert hashlib.sha256(json.dumps(old,separators=(',',':')).encode()).hexdigest()==s['input_digest']
   if not new or metric(new)[1]>=mo[1]:
    results.append({'id':i,'unit':u,'status':'no admitted strict win','before':mo});continue
   mn=metric(new);assert mn[0]<=mo[0] and mn[1]<mo[1] and mn[2]<=mo[2]
   assert all(g[0] in (17,33,34,49) and len(g)==1+(g[0]%64)//16 and len(set(g[1:]))==len(g)-1 and all(isinstance(q,int) and 0<=q<900 for q in g[1:]) for g in new)
   qids=sorted({q for g in old+new for q in g[1:]})
   op,_,_=poly(old,qids);np,_,_=poly(new,qids);assert op==np,f'ANF failed {i}'
   w=dict(id=i,unit=u,start=s['start'],end=s['end'],old_ops=mo[1],old_cost=mo[0],ccx=mn[0],old_cxeq=mo[2],new_cxeq=mn[2],ops=new,input_digest=s['input_digest'])
   wins.append(w)
   results.append({'id':i,'unit':u,'status':'admitted exact','before':mo,'after':mn,'physical_wires':len(qids)})
   stats['wins']+=1;stats['saved_ops']+=mo[1]-mn[1];stats['saved_cxeq']+=mo[2]-mn[2];stats['saved_t']+=mo[0]-mn[0]
  unitstats.append(stats)
if missing and not a.partial:raise RuntimeError(f'missing/incomplete units {missing}')
wins.sort(key=lambda w:w['start']);assert all(x['end']<=y['start'] for x,y in zip(wins,wins[1:]))
out={'source_sha256':h,'complete':not missing,'missing_units':missing,'units_processed':len(unitstats),'windows_checked':len(ids),'wins':wins,'saved_ops':sum(x['saved_ops'] for x in unitstats),'saved_t':sum(x['saved_t'] for x in unitstats),'saved_cxeq':sum(x['saved_cxeq'] for x in unitstats),'unit_stats':unitstats,'results':results}
if not missing:assert len(ids)==413
(R/a.output).write_text(json.dumps(out,separators=(',',':'))+'\n')
print({k:v for k,v in out.items()if k not in ('wins','unit_stats','results')},'wins',len(wins))
