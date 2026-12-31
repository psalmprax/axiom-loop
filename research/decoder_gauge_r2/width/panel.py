from virtual_window import *
import csv,collections
life=[{k:int(v)for k,v in x.items()}for x in csv.DictReader(open(P/'lifetimes.tsv'),delimiter='\t')]
e=collections.defaultdict(int);start=collections.defaultdict(list);end=collections.defaultdict(list)
for x in life:
 e[x['start']]+=1;e[x['end']+1]-=1;start[x['start']].append(x['q']);end[x['end']].append(x['q'])
a=last=0;peaks=[]
for t,d in sorted(e.items()):
 if a==60:peaks.append((last,t-1))
 a+=d;last=t
# merge adjacent peaks from unrelated events
merged=[]
for a,b in peaks:
 if merged and merged[-1][1]+1==a:merged[-1]=(merged[-1][0],b)
 else:merged.append((a,b))
peaks=merged
# efficient monotone operand offsets 
results=[];counts=collections.Counter()
with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
 pos=104
 for _ in range(struct.unpack_from('<I',mm,28)[0]):pos+=16+struct.unpack_from('<Q',mm,pos+8)[0]
 sec={}
 while pos<len(mm):
  k,n=struct.unpack_from('<QQ',mm,pos);pos+=16;sec[k]=(pos,n);pos+=n
 def arr(k):o,n=sec[k];return np.frombuffer(mm,dtype='u1' if k==1 else '<u4',offset=o,count=n//(1 if k==1 else 4))
 op=arr(1);ar={k:arr(k) for k in range(2,10)};ix={k:0 for k in range(2,10)};prev=0
 for a,b in peaks:
  if b-a+1>2048:counts['outside_length_budget']+=1;continue
  if len(start[a])!=1 or len(end[b])!=1:counts['multiple_boundary']+=1;continue
  h,freed=start[a][0],end[b][0]
  if h==freed:counts['same_hole_closure']+=1;continue
  if op[b]!=80:counts['non_HMR_closure']+=1;continue
  m=op[prev:a]
  for k,bits in [(2,48),(3,48),(4,48),(5,32),(6,32),(7,16)]:ix[k]+=int(np.count_nonzero(m&48==bits))
  ix[8]+=int(np.count_nonzero(m&64));ix[9]+=int(np.count_nonzero(m&128));prev=b+1
  ops=[]
  for i in range(a,b+1):
   o=int(op[i]);kq={16:[7],32:[5,6],48:[2,3,4],0:[]}[o&48];kv=kq+([8] if o&64 else [])+([9] if o&128 else [])
   vals=[]
   for k in kv:vals.append(int(ar[k][ix[k]]));ix[k]+=1
   ops.append((o,tuple(vals)))
  try:old,new,stats=compile_peak(ops,h,freed)
  except (ValueError,KeyError) as exc:counts[str(exc)]+=1;continue
  # Only keep if HMR target matches freed logical wire.
  if ops[-1][1][0]!=freed:counts['mismatched_reset']+=1;continue
  t=lambda xs:sum(x.split()[0] in ('CCX','CCZ','CSWAP') for x in xs)
  results.append({"start":a,"end":b,"hole":h,"freed":freed,"old_T":t(old),"new_T":t(new),"old_ops":len(old),"new_ops":len(new),"stats":stats})
  counts['accepted']+=1
 del ar,op,m
print(len(peaks),dict(counts))
(P/'peak-panel-result.json').write_text(json.dumps({"peak_count":len(peaks),"counts":counts,"accepted":results,"scope":"bounded local reconstruction proposals; first peak independently native-tested, others not yet native-replayed"},sort_keys=True,indent=2))
