"""Global mutually exclusive case ledger: exact identities, input uniqueness, dispositions."""
from pathlib import Path
import json,hashlib,collections
P=Path(__file__).parent
ranges={'extension':(0,160),'morphisms':(160,320),'descent':(320,480),'lattice':(480,640),'engine':(640,820),'stem':(820,1000)}
allids=set();allhash=set();rows=[];summary=[]
for track,(lo,hi)in ranges.items():
 f=P/track/'cases.json';raw=f.read_bytes();x=json.loads(raw)
 assert isinstance(x,list)and sorted(r['id']for r in x)==list(range(lo,hi))
 counts=collections.Counter()
 for r in x:
  i=r['id'];assert type(i)is int and i not in allids
  # Distinct actual inputs, not IDs; domain metadata included when part of math.
  h=hashlib.sha256(json.dumps(r['input'],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
  assert h not in allhash,(track,i,'duplicate input')
  allids.add(i);allhash.add(h)
  assert r['status'] in {'pass','refused','counterexample','failed'}
  counts[r['status']]+=1;rows.append({'id':i,'track':track,'input_sha256':h,'status':r['status']})
 assert not counts['failed'],(track,counts)
 summary.append({'track':track,'id_range':[lo,hi-1],'cases':len(x),'statuses':dict(counts),'file_sha256':hashlib.sha256(raw).hexdigest()})
assert allids==set(range(1000)) and len(allhash)==1000
c=collections.Counter(r['status']for r in rows)
out={'exact_unique_cases':1000,'unique_input_hashes':1000,'workers_concurrent':6,'no_duplicated_case_ownership':True,'statuses':dict(c),'track_summaries':summary,'cases':rows}
(P/'aggregate.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='cases'})
