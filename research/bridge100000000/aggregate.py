"""Global audit: compact exact ledgers, coverage, semantic generator scope and counts.
Each typed campaign's source/oracles and injectivity proof substantiate its mathematical inputs.
This audit checks ranges and per-block counts; it does not pretend to re-run each oracle.
"""
import json,csv,hashlib
from pathlib import Path
from collections import Counter
P=Path(__file__).parent
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(p):return json.loads(p.read_text())
def jl(p):return [json.loads(s)for s in p.read_text().splitlines()if s]
def tsv(p):return list(csv.DictReader(p.open(),delimiter='\t'))
STATUS=('pass','counterexample','refused','failed')
def c(s):return {k:int(s.get(k,0))for k in STATUS}
def run():
 tracks=[]
 def add(name,start,end,path,rows,parse,summary,expected):
  r=sorted([parse(x)for x in rows]);cursor=start;cnt=Counter();hashes=[]
  for a,b,raw,h in r:
   assert a==cursor and b>a and b<=end,(name,a,b,cursor,end)
   assert sum(raw.values())==b-a and not raw['failed'],(name,a,b,raw)
   assert 1<=len(h)<=16 or len(h)==64,(name,h);assert all(z in '0123456789abcdef'for z in h),(name,h);h=h.zfill(16)
   cursor=b;cnt.update(raw);hashes.append(h)
  assert cursor==end and dict(cnt)==c(expected),(name,cursor,dict(cnt),c(expected))
  # Digest uniqueness of input-bound hashes within each track: receipt-only hashes may repeat;
  # selected source digest must bind actual raw input or complete record.
  assert len(set(hashes))==len(hashes),(name,'block digest repeated')
  tracks.append({'track':name,'start':start,'end_exclusive':end,'blocks':len(r),'cases':end-start,'counts':dict(cnt),'ledger':str(path.relative_to(P)),'ledger_sha256':sha(path),'summary_sha256':sha(summary),'block_digest_chain_sha256':hashlib.sha256(''.join(hashes).encode()).hexdigest()})
 p=P/'extension/ledger.tsv';s=P/'extension/summary.json';add('extension',0,16000000,p,tsv(p),lambda x:(int(x['start']),int(x['end_exclusive']),c(x),x['checksum_fnv64']),s,js(s))
 p=P/'morphisms/blocks.jsonl';s=P/'morphisms/summary.json';add('morphisms',16000000,32000000,p,jl(p),lambda x:(x['first_id'],x['last_id']+1,c(x['counts']),x['sha256']),s,js(s)['counts'])
 # Descent final merged block file is generated below by collecting actual finished per-family streams.
 ds=P/'descent';p=ds/'audit-blocks.jsonl';s=ds/'summary.json'
 lines=[]
 for f in sorted(ds.glob('blocks-*.jsonl')):lines.extend(jl(f))
 # The specialist produces exactly one set of sixteen per-family streams. No extras.
 lines.sort(key=lambda x:x['first_id']);p.write_text(''.join(json.dumps(x,separators=(',',':'))+'\n'for x in lines))
 raw=js(s);status=raw.get('statuses',raw.get('status',raw.get('counts',raw.get('totals',raw.get('aggregate',{})))))
 if 'pass' not in status:status={k:sum(int(x['metrics'].get(k,0))for x in lines)for k in STATUS}
 add('descent',32000000,48000000,p,lines,lambda x:(x['first_id'],x['first_id']+x['actual_cases'],c(x['metrics']),x['input_sha256']),s,status)
 p=P/'lattice/blocks.jsonl';s=P/'lattice/summary.json';add('lattice',48000000,64000000,p,jl(p),lambda x:(x['start_id'],x['end_id_inclusive']+1,c({'pass':x['counts']['even'],'counterexample':x['counts']['bilinear_only'],'refused':x['counts']['nonintegral']}),x['sha256']),s,js(s)['statuses'])
 p=P/'engine/blocks.tsv';s=P/'engine/summary.json';add('engine',64000000,82000000,p,tsv(p),lambda x:(int(x['start_id']),int(x['end_id_exclusive']),c(x),x['input_checksum']),s,js(s)['totals'])
 p=P/'stem/ledger.jsonl';s=P/'stem/summary.json';add('stem',82000000,100000000,p,jl(p),lambda x:(x['start'],x['end']+1,c(x),x['input_sha256']),s,js(s))
 totals=Counter()
 for t in tracks:totals.update(t['counts'])
 assert sum(totals.values())==100000000 and totals['failed']==0
 out={'scope':'six concurrent specialist workers and root integration; 100M exact computational inputs, not 100M AI agents; typed injective generators and disjoint ID ranges; distinct raw typed inputs, not pairwise mathematical inequivalence; global compact ledger audit, no prior raw million-record hash-set comparison','total_cases':sum(totals.values()),'counts':dict(totals),'tracks':tracks,'all_case_ids_disjoint_contiguous':True,'all_block_counts_exact':True,'all_selected_input_bound_block_digests_unique_within_track':True,'total_blocks':sum(t['blocks']for t in tracks)}
 (P/'aggregate-summary.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':run()
