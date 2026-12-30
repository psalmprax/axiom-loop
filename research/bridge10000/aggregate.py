"""Global mutual-exclusion audit; cases are mathematical inputs, not agent instances."""
import json,hashlib,collections
from pathlib import Path
P=Path(__file__).parent
ranges={'extension':(0,1600),'morphisms':(1600,3200),'descent':(3200,4800),'lattice':(4800,6400),'engine':(6400,8200),'stem':(8200,10000)}
seen=set();inputs=set();rows=[];tracks=[]
for name,(lo,hi)in ranges.items():
 f=P/name/'cases.json';blob=f.read_bytes();c=json.loads(blob);assert isinstance(c,list) and sorted(r['id']for r in c)==list(range(lo,hi)),name
 counts=collections.Counter()
 for x in c:
    i=x['id'];assert type(i)is int and i not in seen;seen.add(i)
    h=hashlib.sha256(json.dumps(x['input'],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    assert h not in inputs,(name,i,'same input');inputs.add(h)
    assert x['status'] in {'pass','refused','counterexample','failed'};counts[x['status']]+=1
    rows.append({'id':i,'track':name,'input_sha256':h,'status':x['status']})
 assert not counts['failed'],(name,counts)
 tracks.append({'track':name,'id_range':[lo,hi-1],'cases':len(c),'statuses':dict(counts),'file_sha256':hashlib.sha256(blob).hexdigest()})
assert seen==set(range(10000))and len(inputs)==10000
out={'exact_unique_cases':10000,'unique_input_hashes':10000,'concurrent_specialists':6,'no_duplicated_input_or_case_id':True,'statuses':dict(collections.Counter(r['status']for r in rows)),'tracks':tracks,'cases':rows}
(P/'aggregate.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='cases'})
