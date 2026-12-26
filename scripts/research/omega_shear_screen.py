"""Full-source exact unconditional affine-shear screen (pinned KMB).
Greedily split noncommuting source regions, and compare several fixed
non-overlap tilings if the complete commuting block is not cheaper.
"""
import json,sys,time,collections,functools,hashlib
from pathlib import Path
from axiom_gtc.omega_affine_shear import discover,normalize,remap,insert
from axiom_gtc.omega_chart_compiler import Unsupported,cost
from apedp_dyn.omega_chart_certificate import verify_monomial
sys.path.insert(0,'r25')
from compile_checkpoints import op_counts,window
R=Path('../omega-r4/local')
def partition(ops):
 A={};D={};db={};fb={};start=0;cnt=0;w=set()
 def close(i):
  nonlocal A,D,db,fb,start,cnt,w
  result=(start,i,cnt);A={};D={};db={};fb={};start=i;cnt=0;w=set()
  return result
 for i,(o,q,_,_) in enumerate(ops):
  if len(w|set(q))>64:
   r=close(i)
   if r[-1]>=2:yield r
  if o=='CCX':
   a,b,t=q;d=D.get(t,1<<t);x,y=A.get(a,1<<a),A.get(b,1<<b)
   if any((z&v).bit_count()%2 for z in (x,y) for v in db.values()) or any((d&z).bit_count()%2 for z in fb.values()):
    r=close(i)
    if r[-1]>=2:yield r
    d=1<<t;x=1<<a;y=1<<b
   insert(db,d);insert(fb,x);insert(fb,y);cnt+=1
  elif o=='CX':
   a,t=q;A[t]=A.get(t,1<<t)^A.get(a,1<<a);D[a]=D.get(a,1<<a)^D.get(t,1<<t)
  elif o=='SWAP':
   a,t=q;A[a],A[t]=A.get(t,1<<t),A.get(a,1<<a);D[a],D[t]=D.get(t,1<<t),D.get(a,1<<a)
  elif o!='X':raise ValueError(o)
  w.update(q)
 if cnt>=2:yield start,len(ops),cnt
@functools.lru_cache(maxsize=12000)
def candidate(norm,n,rounds):
 try:
  r=discover(n,norm,max_rounds=rounds)
  proof=verify_monomial(n,norm,r['operations'])
  return r,proof
 except (Unsupported,ValueError) as e:return str(e),None
def optimize(ops):
 def solve(a,b,rounds=0):
  if b-a<=1:return None
  w,nn=normalize(ops[a:b]);norm=tuple(nn)
  r,p=candidate(norm,len(w),rounds)
  if p is None:return None
  return (a,b,remap(r['operations'],w),r,p)
 optimal=[]
 for a,b,nc in partition(ops):
  c=solve(a,b)
  if c is not None:optimal.append(c);continue
  # Alternate partitioning can find low-rank shear subsets even when the
  # full output basis is not competitive.
  if nc<=3:continue
  at=[j for j in range(a,b) if ops[j][0]=='CCX'];best=[];bs=0
  for size in (2,4,8,16):
   for shift in (0,1):
    trial=[];saved=0
    for j in range(shift,len(at),size):
     if j+1>=len(at):break
     aa=at[j];bb=at[min(j+size,len(at))-1]+1
     z=solve(aa,bb)
     if z is not None:trial.append(z);saved+=z[3]['source_costed']-z[3]['candidate_costed']
    if saved>bs:best=trial;bs=saved
  optimal+=best
 return sorted(optimal)
def main():
 blocks=[tuple(map(int,l.split())) for l in (R/'shear-blocks.tsv').read_text().splitlines()]
 # Screen a complete deterministic source prefix, then continue to all blocks.
 off=[0]*5;prev=0;records=[];total_old=total_new=covered_ops=0;start=time.monotonic()
 for i,(a,b,nc) in enumerate(blocks):
  off=[x+y for x,y in zip(off,op_counts(prev,a))];prev=a
  ops=window(a,b,off)
  assert len(ops)==b-a and cost(ops)==nc
  cs=optimize(ops)
  for aa,bb,new,r,cert in cs:
   old=ops[aa:bb];proof=verify_monomial(900,old,new)
   assert proof['candidate_costed']<proof['source_costed']
   total_old+=proof['source_costed'];total_new+=proof['candidate_costed'];covered_ops+=len(old)
   records.append(dict(start=a+aa,end=a+bb,source_costed=proof['source_costed'],candidate_costed=proof['candidate_costed'],target_rank=r['target_rank'],control_dimension=r['control_dimension'],source_sha256=hashlib.sha256(json.dumps(old,separators=(',',':')).encode()).hexdigest(),replacement=new,proof=proof))
  if i%100==99 or i==len(blocks)-1:
   out=dict(scope='Unconditional exact signed permutation blocks; source intervals disjoint; no full-width reduction.',blocks_screened=i+1,total_blocks=len(blocks),windows=len(records),source_costed=total_old,candidate_costed=total_new,savings=total_old-total_new,source_ops=covered_ops,elapsed_sec=time.monotonic()-start,cache=str(candidate.cache_info()),records=records)
   (R/'shear-screen.partial.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
   print({k:v for k,v in out.items() if k!='records'},flush=True)
 if records:(R/'shear-screen.json').write_text((R/'shear-screen.partial.json').read_text())
if __name__=='__main__':main()
