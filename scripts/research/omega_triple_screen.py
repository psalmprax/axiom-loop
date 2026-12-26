"""Research screen on certified R3 DQI entry frames.
May generate overlapping candidates; never assert whole-circuit allocation.
Usage from quantum-lower-qubit, with sibling GTC/APEDP on PYTHONPATH.
"""
import json,sys,glob,collections,time,hashlib,concurrent.futures,os
from pathlib import Path
from axiom_gtc.omega_chart_compiler import compile_chart,from_affine_rows,cost,Unsupported,polar_cost
from axiom_gtc.omega_triple_pivot import advance_three as advance_block
from axiom_gtc.omega_quadratic_decoder import synthesize_decoder
from apedp_dyn.omega_chart_certificate import verify_chart,check_affine_entry,verify_decoder
sys.path.insert(0,'r25')
from compile_checkpoints import op_counts,window
R=Path('../omega-r3/local');MEASUREMENT='--measurement-reservoir' in sys.argv;OUT=Path('../omega-r6/local/triple-screen');OUT.mkdir(parents=True,exist_ok=True)
RANDOM_BASE=200000 if MEASUREMENT else None
def rows(i):
 p=R/'frames'/f'frame-{i}.txt';c,u=map(int,p.read_text().splitlines()[0].split());cols=list(map(int,p.read_text().splitlines()[1].split()))
 return [sum((1<<q) for q,v in enumerate(cols) if v>>j&1)|(((c>>j)&1)<<900) for j in range(64) if u>>j&1]
def task(arg):
 i,a,orig,frame_rows,ops=arg;rec=[];fails=collections.Counter();best=None;attempts=0
 count=collections.Counter(q[-1] for o,q,b,g in ops[:max(orig['source_ops'] if isinstance(orig,dict) else orig,200)] if o=='CCX')
 targets=[q for q,_ in count.most_common()]
 allrank=len(frame_rows)
 candidates=[{orig['omitted']:orig['initial']}] if isinstance(orig,dict) else []
 # Prefer original known relation, then select independent expensive update
 # targets and the lowest-popcount support columns.
 for k in sorted({min(allrank,j) for j in (2,4,8)}):
  if k<1:continue
  for pref in [targets,list(reversed(targets))] if k<=2 else [targets]:
   try:rr=from_affine_rows(900,frame_rows,rank=k,preferred=pref)
   except (ValueError,Unsupported) as e:fails[str(e)]+=1;continue
   if rr not in candidates:candidates.append(rr)
 depth=0;ends=[]
 old_len=orig['source_ops'] if isinstance(orig,dict) else int(orig)
 for j,(o,*_) in enumerate(ops,1):
  depth+=(o=='PUSH_CONDITION')-(o=='POP_CONDITION')
  if depth<0:break
  if not depth and (j<=32 or j%16==0 or j in {old_len,old_len+1,old_len+10,old_len+100,len(ops)}):ends.append(j)
 if not ends:return dict(frame=i,attempts=0,failures={},records=[])
 for entry in candidates:
  attempts+=1
  try:
   check_affine_entry(900,frame_rows,entry)
   c=compile_chart(900,entry,ops,boundaries=ends,cap=128,max_degree=3,pivot_limit=4,max_pivots=2,partial=True,random_base=RANDOM_BASE,advance_fn=advance_block)
  except (ValueError,Unsupported) as e:fails[str(e)]+=1;continue
  if c['stop']:fails[c['stop']]+=1
  if not c['source_steps']:continue
  source_prefix=[0];cand_prefix=[0]
  for o,*_ in ops:source_prefix.append(source_prefix[-1]+int(o in ('CCX','CCZ','CSWAP')))
  for o,*_ in c['operations']:cand_prefix.append(cand_prefix[-1]+int(o in ('CCX','CCZ','CSWAP')))
  choices=[(j,l,cx) for j,l,cx in c['cuts']]
  last=(c['source_steps'],len(c['operations']),c['final'])
  if not choices or choices[-1]!=last:choices.append(last)
  scored=[]
  for j,l,cx in choices:
   if not j:continue
   rel={u:frozenset(p) for u,p in cx['relations']}
   if any(m.bit_count()>2 for p in rel.values() for m in p):continue
   est=min(sum(polar_cost(p) for p in rel.values()),len({m for p in rel.values() for m in p if m.bit_count()==2}))
   net=source_prefix[j]-cand_prefix[l]-est
   if net>=-1:scored.append((net,j,l,rel))
  if not scored:continue
  # Optimize best-cost and longest balanced reconstructions independently.
  shortlist=sorted(scored,key=lambda x:(x[0],x[1]),reverse=True)[:3]
  long=max(scored,key=lambda x:(x[1],x[0]))
  if long not in shortlist:shortlist.append(long)
  for _,j,l,rel in shortlist:
   dec=synthesize_decoder(rel,max_rounds=2)
   net=source_prefix[j]-cand_prefix[l]-dec['costed']
   if net<0:continue
   # Recompile exactly to the selected endpoint; independent checker validates
   # the actual operations, costed gates, chart and all carried boundaries.
   ck=[k for k in ends if k<j]+[j]
   try:
    cc=compile_chart(900,entry,ops[:j],boundaries=ck,cap=128,max_degree=3,pivot_limit=4,max_pivots=2,random_base=RANDOM_BASE,advance_fn=advance_block)
    cert=verify_chart(900,entry,ops[:j],cc,boundaries=ck)
    dc=verify_decoder(900,rel,dec['operations'])
   except (ValueError,Unsupported) as e:fails['cert:'+str(e)]+=1;continue
   if cc['final']['relations']!=[[k,sorted(v)] for k,v in sorted(rel.items())]:raise RuntimeError('nondeterministic chart')
   prev_slots=cc['initial']['slots'];block_pivots=0
   for kind,idx,end,chart in cc['trace']:
    if chart is not None:
     if kind=='pivot' and sum(a!=b for a,b in zip(prev_slots,chart['slots']))>1:block_pivots+=1
     prev_slots=chart['slots']
   rec0=dict(block_pivots=block_pivots,random_outcomes=len(cc.get('reservoir',[])),frame=i,start=a,end=a+j,former_window_end=a+old_len,width=cc['width'],rank=len(entry),source_costed=cc['source_costed'],candidate_costed=cc['emitted_costed'],decoder_costed=dc['costed'],net_saved=net,pivots=cc['pivots'],nonlinear_steps=cc['nonlinear_steps'],source_ops=j,compiled_ops=len(cc['operations']),entry_rows=len(frame_rows),proof=cert,decoder_proof=dc)
   # Preserve only nonlinear or genuinely pivoting records.
   if not (cc['pivots'] or cc['nonlinear_steps']):continue
   rec.append(rec0)
   if best is None or (net,900-cc['width'],j)>best[0]:
    best=((net,900-cc['width'],j),dict(record=rec0,rows=frame_rows,entry=entry,source=ops[:j],compiled=cc,decode=dec))
   break
 if best is not None:
  (OUT/f'chart-frame-{i}.json').write_text(json.dumps(best[1],separators=(',',':'))+'\n')
 return dict(frame=i,attempts=attempts,failures=dict(fails),records=rec)
def main():
 groups={i:(a,b) for i,a,b in (map(int,l.split()) for l in (R/'peak900.tsv').read_text().splitlines())}
 frames={i:(g,a,b,r) for i,g,a,b,r in (map(int,l.split()) for l in (R/'frames'/'segments.tsv').read_text().splitlines())}
 orig={r['frame']:r for r in json.loads((R/'virtual-dqi-open.json').read_text())['results']}
 # All 74 open nonlinear windows; extend across multiple consecutive source
 # arithmetic operations, including out of the original affine window.
 sel=sorted(orig,key=lambda i:frames[i][1]);off=[0]*5;prev=0;tasks=[]
 for i in sel:
  g,a,b,r=frames[i];length=orig[i]['source_ops']
  extension=350
  finish=min(groups[g][1]+extension,a+max(128,min(900,length+extension)))
  off=[x+y for x,y in zip(off,op_counts(prev,a))];prev=a
  ops=window(a,finish,off)
  tasks.append((i,a,orig[i],rows(i),ops))
 print('tasks',len(tasks),flush=True);start=time.monotonic();records=[];fail=collections.Counter();attempts=0;complete=0
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
  for f in concurrent.futures.as_completed([pool.submit(task,t) for t in tasks]):
   try:d=f.result()
   except Exception as e: print('worker ERROR',repr(e),flush=True);fail['worker:'+str(e)]+=1;continue
   complete+=1;attempts+=d['attempts'];fail.update(d['failures']);records+=d['records']
   print('frame',d['frame'],'records',len(d['records']),'best',max((x['net_saved'] for x in d['records']),default=None),'elapsed',round(time.monotonic()-start,1),flush=True)
   res=dict(scope='Actual pinned DQI source windows, local proof only; potentially overlapping. Exit reconstruction uses full logical width.',frames_completed=complete,total_frames=len(tasks),attempts=attempts,failures=dict(fail),records=records,full_circuit_verified=False)
   (OUT/'chart-screen.json').write_text(json.dumps(res,indent=2)+'\n')
if __name__=='__main__':main()
