import sys,json,hashlib
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tensor-refeed/native'))
from verify_tensor17 import K,sha
source=ROOT/'tensor-refeed/native/geo-tensor17.kmb'
h=sha(source); assert h=='7e24aae3879289d676b09d0da416cc902bccf24351e9236fce30d60978efce80'
inventory=json.load(open(ROOT/'bridge-refeed/tensor/inventory.json'))['rows']
prior=sorted(json.load(open(ROOT/'tensor-refeed/source/combined-plan-stopped.json'))['wins'],key=lambda x:x['start'])
pmap={w['start']:w for w in prior}
rows=[]
for i,r in enumerate(sorted(inventory,key=lambda x:x['start'])):
 a,b=r['start'],r['end'];delta=sum(len(w['ops'])-w['old_ops'] for w in prior if w['end']<=a);a1=a+delta
 prev=pmap.get(a); b1=a1+(len(prev['ops']) if prev else b-a)
 rows.append(dict(id=i,unit=i%100,start=a1,end=b1,prior_start=a,prior_end=b,kind=r['kind'],n=r['n'],cost=r['cost'],refeed=prev is not None))
assert len(rows)==413 and all(x['end']<=y['start'] for x,y in zip(rows,rows[1:]))
k=K(source);ranks=k.rank([p for r in rows for p in (r['start'],r['end'])])
for r in rows:
 try:
  r['ops']=k.literal(r['start'],r['end'],ranks)
  assert len(r['ops'])==r['end']-r['start']
  r['cost']=sum(g[0]==49 for g in r['ops'])
  if r['refeed']: assert r['ops']==pmap[r['prior_start']]['ops']
  r['input_digest']=hashlib.sha256(json.dumps(r['ops'],separators=(',',':')).encode()).hexdigest()
 except (AssertionError,ValueError) as e:
  r['excluded']=str(e) or 'unsupported literal'
  r.pop('ops',None)
out=ROOT/'swarm100/input'
for u in range(100):
 rs=[r for r in rows if r['unit']==u]
 p=out/f'unit-{u:03}.json'
 p.write_text(json.dumps({'source_sha256':h,'unit':u,'windows':rs},separators=(',',':'))+'\n')
m={'source_sha256':h,'windows':len(rows),'units':100,'unique_nonoverlapping':True,'refeed_windows':sum(r['refeed'] for r in rows),'excluded':sum('excluded' in r for r in rows),'unit_counts':{str(u):sum(r['unit']==u for r in rows) for u in range(100)},'window_index':[{k:v for k,v in r.items() if k!='ops'} for r in rows]}
(ROOT/'swarm100/manifest.json').write_text(json.dumps(m,indent=2)+'\n')
print({k:v for k,v in m.items() if k not in ('unit_counts','window_index')},flush=True)
