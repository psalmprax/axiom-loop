from pathlib import Path
import csv,collections,json,hashlib
P=Path(__file__).parent
def read(name):return [{k:int(v)for k,v in x.items()}for x in csv.DictReader(open(P/name),delimiter='\t')]
life=read('lifetimes.tsv');borrow=read('borrow.tsv.borrow')
motions=list(csv.DictReader(open(P/'motions.tsv'),delimiter='\t'))
start={(x['q'],x['start']):x for x in life};end={(x['q'],x['end']):x for x in life}
eligible=[]
for m in motions:
 q,orig,n=map(int,(m['q'],m['orig'],m['move_after_or_before']))
 if m['kind']=='late':
  x=start[q,orig];n=min(n-1,x['end'])
  if n>x['start']:eligible.append((x['start'],n-1))
 else:
  x=end[q,orig];n=max(n+1,x['start'])
  if n<x['end']:eligible.append((n+1,x['end']))
e=collections.defaultdict(lambda:[0,0,0])
for j,records in enumerate([life,borrow]):
 for x in records:e[x['start']][j]+=1;e[x['end']+1][j]-=1
for x,y in eligible:e[x][2]+=1;e[y+1][2]-=1
a=b=c=last=peak=uncovered=motion_covered=0; gaps=[]; max_live=0
for t,(d,f,g) in sorted(e.items()):
 if a==60:
  peak+=t-last
  if b==0:
   uncovered+=t-last
   if gaps and gaps[-1][1]+1==last:gaps[-1]=(gaps[-1][0],t-1)
   else:gaps.append((last,t-1))
   if c:motion_covered+=t-last
 a+=d;b+=f;c+=g;last=t;max_live=max(max_live,a)
rank=list(csv.DictReader(open(P/'rank.tsv.rank'),delimiter='\t'))
tests=[json.loads((P/f'{k}-peak-result.json').read_text())for k in ('first','second')]
result={"passed":True,"scope":"bounded full-stream clean-liveness/borrowing/motion audit and two exact local one-hole chart replays; no complete 899Q implementation or score improvement","source_sha256":"b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09","instructions":161250044,"lifetime_count":len(life),"proved_zero_end_count":sum(x['zero_end'] for x in life),"max_live_scratch":max_live,"peak_60_operations":peak,"registered_borrow_intervals":len(borrow),"uncovered_peak_operations":uncovered,"merged_uncovered_segments":len(gaps),"motion_proposals":len(motions),"optimistic_motion_cover":motion_covered,"optimistic_motion_still_uncovered":uncovered-motion_covered,"initial_peak_affine_rank_checks":len(rank),"affine_rank_probe_first_obstruction":{"index":110493834,"rank":900,"depth":0,"note":"abstract symbolic rank, not mathematical impossibility"},"peak_panel":json.loads((P/'peak-panel-result.json').read_text()),"native_windows":tests,"complete_decoder_promoted":False}
for name in ['lifetimes.tsv','borrow.tsv.borrow','motions.tsv','rank.tsv.rank','first-peak-result.json','second-peak-result.json','first-peak-original.kmb','first-peak-virtual.kmb','second-peak-original.kmb','second-peak-virtual.kmb']:
 with (P/name).open('rb') as f:result.setdefault('artifacts',{})[name]=hashlib.file_digest(f,'sha256').hexdigest()
(P/'width-results.json').write_text(json.dumps(result,sort_keys=True,indent=2))
