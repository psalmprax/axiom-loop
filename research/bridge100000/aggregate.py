"""Global 100k-case mutual exclusion and prior-panel raw-input collision audit."""
import json,hashlib,collections
from pathlib import Path
P=Path(__file__).parent
ranges={'extension':(0,16000),'morphisms':(16000,32000),'descent':(32000,48000),'lattice':(48000,64000),'engine':(64000,82000),'stem':(82000,100000)}
def hashed(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
prior=set()
for folder in ('bridge1000','bridge10000'):
 for track in ranges:
  p=P.parent/folder/track/'cases.json'
  if p.exists():prior.update(hashed(x['input'])for x in json.load(open(p)))
seen=set();inputs=set();rows=[];tracks=[]
for name,(lo,hi)in ranges.items():
 f=P/name/'cases.json';blob=f.read_bytes();c=json.loads(blob);assert isinstance(c,list) and sorted(r['id']for r in c)==list(range(lo,hi)),name
 counts=collections.Counter()
 for x in c:
    i=x['id'];assert type(i)is int and i not in seen;seen.add(i)
    h=hashed(x['input']);assert h not in inputs,(name,i,'same input');assert h not in prior,(name,i,'prior raw-input collision');inputs.add(h)
    assert x['status'] in {'pass','refused','counterexample','failed'};counts[x['status']]+=1
    rows.append({'id':i,'track':name,'input_sha256':h,'status':x['status']})
 assert not counts['failed'],(name,counts)
 tracks.append({'track':name,'id_range':[lo,hi-1],'cases':len(c),'statuses':dict(counts),'file_sha256':hashlib.sha256(blob).hexdigest()})
 print(name,counts,flush=True)
assert seen==set(range(100000))and len(inputs)==100000
out={'exact_unique_cases':100000,'unique_input_hashes':100000,'prior_input_hashes_checked':len(prior),'no_prior_raw_input_collision':True,'concurrent_specialists':6,'no_duplicated_input_or_case_id':True,'statuses':dict(collections.Counter(r['status']for r in rows)),'tracks':tracks,'cases':rows}
(P/'aggregate.json').write_text(json.dumps(out,separators=(',',':'))+'\n');print({k:v for k,v in out.items()if k!='cases'})
