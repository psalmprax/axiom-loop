"""Global cross-worker audit of IDs and canonical raw mathematical input hashes."""
from pathlib import Path
import json,gzip,hashlib,time,collections
P=Path(__file__).parent
ranges=(('extension',0,160000),('morphisms',160000,320000),('descent',320000,480000),('lattice',480000,640000),('engine',640000,820000),('stem',820000,1000000))
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).digest()
def file_sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def audit():
 start=time.monotonic();prior=set();prior_count=0
 for old in ('bridge1000','bridge10000','bridge100000'):
  for track,_,_ in ranges:
   for row in json.loads((P.parent/old/track/'cases.json').read_text()):
    prior.add(digest(row['input']));prior_count+=1
 assert prior_count==111000
 seen=set();totals=collections.Counter();tracks={};overlap=0
 with gzip.open(P/'aggregate-input-ledger.jsonl.gz','wt',compresslevel=3)as f:
  for name,lo,hi in ranges:
   p=P/name/'cases.jsonl.gz';counts=collections.Counter();ids=bytearray(hi-lo);n=0
   with gzip.open(p,'rt')as src:
    for s in src:
     row=json.loads(s);i=row['id'];status=row['status'];assert type(i)is int and lo<=i<hi and not ids[i-lo],(name,i)
     ids[i-lo]=1;n+=1;h=digest(row['input']);assert h not in seen,(name,i,'repeated canonical input');seen.add(h)
     overlap+=h in prior;assert status in ('pass','counterexample','refused','failed'),(name,status);counts[status]+=1
     f.write(json.dumps({'id':i,'track':name,'input_sha256':h.hex(),'status':status},separators=(',',':'))+'\n')
   assert n==hi-lo and sum(ids)==hi-lo,(name,n)
   tracks[name]={'range':[lo,hi-1],'cases':n,'counts':dict(counts),'cases_gzip_sha256':file_sha(p),'cases_gzip_bytes':p.stat().st_size}
   totals.update(counts);print(name,n,dict(counts),flush=True)
 assert len(seen)==1000000 and overlap==0 and totals['failed']==0,(len(seen),overlap,totals)
 result={'scope':'six actual specialist workers with disjoint computational case IDs; not one million LLM agents, proof of no canonical raw-input collision, not proof of mathematical inequivalence','total':sum(totals.values()),'unique_canonical_inputs':len(seen),'prior_case_count':prior_count,'prior_unique_raw_inputs':len(prior),'cross_version_raw_input_overlap':overlap,'counts':{k:totals[k] for k in ('pass','counterexample','refused','failed')},'tracks':tracks,'input_ledger_sha256':file_sha(P/'aggregate-input-ledger.jsonl.gz'),'seconds':time.monotonic()-start}
 (P/'aggregate-summary.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
if __name__=='__main__':audit()
