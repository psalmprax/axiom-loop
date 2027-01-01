"""Exact dual rank chart proposal, then real pinned GTC linear resynthesis."""
import argparse,sys,time,json,gzip
from pathlib import Path
from collections import Counter
import gtc_refeed as gtc
D=Path(__file__).parent;BASE=D.parent.parent
sys.path.insert(0,str(BASE/'qos-r2'/'compiler'))
from optimizer_v3 import precondition
from optimizer_v2 import rank_no_swap
from optimizer import verify_component,independent_rank
from incremental_proof import certify,digest,canonical

def transpose_matrix(rows,m):return [sum(((v>>j)&1)<<i for i,v in enumerate(rows))for j in range(m)]
def transpose_gates(g,c):
 out=[]
 for x in reversed(g):
  if x[0]=='CX':out.append(('CX',x[2],x[1]))
  else:
   assert x[0]=='CCX'and c in x[1:3]
   v=x[2]if x[1]==c else x[1];out.append(('CCX',c,x[3],v))
 return tuple(out)
def main(tag):
 r1=BASE/'qos100k'/'compiler'/'output';r2=BASE/'qos-r2'/'compiler'/'output';out=D/'dual';out.mkdir(exist_ok=True)
 src=gtc.load(r2/f'{tag}-v3-optimized.json.gz');blocks=json.loads((r1/f'{tag}-blocks.json').read_bytes());owners={};per=[[]for _ in blocks]
 for i,b in enumerate(blocks):
  for w in [b['control'],*b['inputs'],*b['outputs']]:owners[w]=i
 for x in src['gates']:per[owners[x[1]]].append(tuple(x))
 assert [list(x)for p in per for x in p]==src['gates']
 stats=Counter();cache={};result=[];rows=[];t=time.perf_counter_ns()
 for i,(b,orig)in enumerate(zip(blocks,per)):
  c,I,O,A=b['control'],b['inputs'],b['outputs'],b['rows'];r=independent_rank(A,len(I));AT=transpose_matrix(A,len(I));pool=[('literal',tuple(orig))]
  for p in ('first','minsum','markowitz'):
   g,rr=precondition(c,O,I,AT,p);assert rr==r;z=transpose_gates(g,c);verify_component(c,I,O,A,z);pool.append(('dual_dedup_'+p,z))
   g,rr=rank_no_swap(c,O,I,AT,p);assert rr==r;z=transpose_gates(g,c);verify_component(c,I,O,A,z);pool.append(('dual_rank_'+p,z))
  if r<=12:
   for th in (3,6):
    g,rr=precondition(c,O,I,AT,'markowitz',th);assert rr==r;z=transpose_gates(g,c);verify_component(c,I,O,A,z);pool.append(('dual_sparse_'+str(th),z))
  label,best=min(pool,key=lambda z:(len(z[1]),z[0]));route=[]
  # Only spend GTC work on a genuinely cheaper dual route; first-stage
  # GTC refeed independently handles the existing original route.
  if len(best)<len(orig):
   stats['dual_raw_wins']+=1;stats['dual_raw_saved']+=len(orig)-len(best)
   best2,route=gtc.optimize_block(best,stats,cache,max_rounds=1)
   verify_component(c,I,O,A,best2);best=best2
  else:best=tuple(orig);label='literal'
  assert gtc.countT(best)==r and len(best)<=len(orig);result.extend(map(list,best));rows.append({'block':i,'source_gates':len(orig),'candidate_gates':len(best),'ccx':r,'dual_route':label,'gtc_rounds':route})
  if (i+1)%100==0:print(tag,i+1,'saved',sum(z['source_gates']-z['candidate_gates']for z in rows),flush=True)
 elapsed=time.perf_counter_ns()-t;cand={**src,'gates':result};gtc.gzwrite(out/f'{tag}-dual-candidate.json.gz',cand)
 rec={'passed':True,'tag':tag,'source_sha256':digest(src),'candidate_sha256':digest(cand),'source_gates':len(src['gates']),'candidate_gates':len(result),'source_CCX':gtc.countT(src['gates']),'candidate_CCX':gtc.countT(result),'stats':dict(stats),'rows':rows,'compiler_ns':elapsed,'scope':'exact dual GF2 rank chart from R2 component transvection recipe, then real pinned GTC affine resynthesis on improved dual blocks; each dual candidate independently arbitrary dirty ANF verified'}
 (out/f'{tag}-dual-receipt.json').write_bytes(canonical(rec));print(tag,'dual candidate',rec['candidate_gates'],rec['candidate_CCX'],rec['candidate_sha256'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('tag',choices=['primary','heldout']);a=p.parse_args();main(a.tag)
