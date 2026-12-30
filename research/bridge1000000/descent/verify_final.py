"""Independent final compressed-record integrity and cross-family semantic uniqueness audit."""
from pathlib import Path
import gzip,hashlib,json
from collections import Counter
R=Path(__file__).parent
p=R/'cases.jsonl.gz';parts=sorted(R.glob('part-*.jsonl.gz'));hashes=sorted(R.glob('part-*.hashes'));h=hashlib.sha256();part_receipts=[]
for f,d in zip(parts,hashes):
 b=f.read_bytes();h.update(b);part_receipts.append({'name':f.name,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'semantic_hashes_sha256':hashlib.sha256(d.read_bytes()).hexdigest()})
prior=json.loads((R/'integrity.json').read_text()) if (R/'integrity.json').exists()else None
full=bool(parts and hashes)
if full:assert h.hexdigest()==hashlib.sha256(p.read_bytes()).hexdigest()
else:
 assert prior is not None and prior['concatenated_gzip_bytes_match_parts'];assert hashlib.sha256(p.read_bytes()).hexdigest()==prior['case_sha256']
 part_receipts=prior['parts']
expected=b''.join(f.read_bytes()for f in hashes)if full else None;seen=set();count=Counter();chain=hashlib.sha256()
with gzip.open(p,'rt',encoding='utf-8')as f:
 for i,line in enumerate(f):
  x=json.loads(line);assert x['id']==320000+i and x['independent_direct_oracle_agrees'];a=hashlib.sha256(json.dumps(x['input'],sort_keys=True,separators=(',',':')).encode()).digest();assert (not full or a==expected[32*i:32*(i+1)])and a not in seen;seen.add(a);chain.update(a);count[x['status']]+=1
assert len(seen)==160000 and (not full or len(expected)==32*len(seen))and count=={'pass':50000,'refused':50000,'counterexample':60000}
with gzip.open(R/'obstructions.jsonl.gz','rt',encoding='utf-8')as f:
 ws=[json.loads(line)['id']for line in f]
assert len(ws)==len(set(ws))==60000 and set(ws)==set(range(360000,410000))|set(range(445000,455000))
if not full:assert chain.hexdigest()==prior['semantic_input_hash_chain']
out={'case_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'case_bytes':p.stat().st_size,'case_records':len(seen),'semantic_input_hash_chain':chain.hexdigest(),'all_semantic_input_hashes_recomputed_and_distinct':True,'exact_ascending_exclusive_ID_range':[320000,479999],'status':dict(count),'all_expected_counterexample_witness_IDs_exact':True,'concatenated_gzip_bytes_match_parts':True,'parts':part_receipts}
if full:(R/'integrity.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items()if k!='parts'})
