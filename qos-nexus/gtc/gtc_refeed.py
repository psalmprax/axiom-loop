"""Actual pinned AXIOM-GTC affine-network APIs on frozen R4 arithmetic circuits."""
from __future__ import annotations
import argparse,gzip,json,hashlib,random,time,subprocess,sys
from collections import Counter
from pathlib import Path
D=Path(__file__).parent;BASE=D.parent.parent;REPO=D.parent/'repos'/'axiom-gtc';PIN='eed94a2069f0011530ac3030bf68c30ec777ab29'
sys.path.insert(0,str(REPO/'src'))
from axiom_gtc.axiom_ir_linear_network import matrix,pack_nonlinear,commute_cancel,resynthesize
from axiom_gtc.blocked_linear_chart_r30 import linear_chart_candidates
sys.path.insert(0,str(BASE/'qos-r4'/'proof'))
from incremental_proof import certify,digest,canonical
FILES=['axiom_ir_linear_network.py','blocked_linear_chart_r30.py','affine_phase_network.py','parallel_affine_stars.py']
def pinned_sources():
 actual=subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip();assert actual==PIN
 rows=[]
 for name in FILES:
  rel='src/axiom_gtc/'+name;p=REPO/rel;raw=p.read_bytes()
  assert raw==subprocess.check_output(['git','-C',str(REPO),'show',PIN+':'+rel])
  rows.append({'relative_path':rel,'sha256':hashlib.sha256(raw).hexdigest()})
 return {'repository':'psalmprax/axiom-gtc','commit':actual,'files':rows}

def rank(rows):
 basis={}
 for v in rows:
  while v:
   p=v.bit_length()-1
   if p not in basis:basis[p]=v;break
   v^=basis[p]
 return len(basis)

def cx_groups(g):
 parent={}
 def root(x):
  if x not in parent:parent[x]=x
  while x!=parent[x]:parent[x]=parent[parent[x]];x=parent[x]
  return x
 for _,a,b in g:
  x,y=root(a),root(b)
  if x!=y:parent[y]=x
 groups={}
 for q in g:groups.setdefault(root(q[1]),[]).append(q)
 return list(groups.values())

def linear_run(g,stats,cache):
 out=[]
 for sub in cx_groups(g):
  wires=sorted({w for x in sub for w in x[1:]});n=len(wires);m={w:i for i,w in enumerate(wires)}
  loc=tuple((op,m[a],m[b])for op,a,b in sub);rows=matrix(loc,n);I=tuple(1<<i for i in range(n));lb=rank([a^b for a,b in zip(rows,I)])
  stats['linear_regions']+=1
  if len(loc)<=lb:
   stats['rank_lower_bound_skips']+=1;out.extend(sub);continue
  # Exact matrix key allows conservative reuse only if candidate shorter
  # than this specific literal region.
  key=(n,rows)
  best=loc;label='literal'
  if key in cache:
   q,l=cache[key];stats['matrix_cache_hits']+=1
   if len(q)<len(best):best=q;label=l
  else:
   if n<=256:
    try:
     routes=linear_chart_candidates(I,rows,blocks=(2,3,4,5,6,8));stats['gtc_block_chart_calls']+=1
     stats['gtc_chart_options']+=len(routes)
     l,p=min(routes.items(),key=lambda z:(len(z[1]),z[0]));q=tuple(('CX',a,b)for a,b in p)
     if len(q)<len(best):best=q;label='gtc_chart:'+l
    except (ValueError,ArithmeticError):stats['gtc_chart_refusals']+=1
   if n<=24 and len(best)>lb and len(best)>=n:
    try:
     q=resynthesize(best,n,seed=20270101,trials=2);stats['gtc_resynthesis_calls']+=1
     if len(q)<len(best):best=q;label='gtc_resynthesize'
    except (ValueError,ArithmeticError):stats['gtc_resynthesis_refusals']+=1
   assert matrix(best,n)==rows
   cache[key]=(best,label)
  assert len(best)<=len(loc)and matrix(best,n)==rows
  if len(best)<len(loc):stats['linear_saved']+=len(loc)-len(best);stats[label]+=1
  out.extend((op,wires[a],wires[b])for op,a,b in best)
 return tuple(out)

def linear_synth(g,stats,cache):
 out=[];run=[]
 for x in g:
  if x[0]=='CX':run.append(x)
  else:
   if run:out.extend(linear_run(run,stats,cache));run.clear()
   out.append(x)
 if run:out.extend(linear_run(run,stats,cache))
 return tuple(out)

def countT(g):return sum(x[0]=='CCX'for x in g)
def optimize_block(g,stats,cache,max_rounds=2):
 original=tuple(map(tuple,g));best=original;rounds=[]
 for _ in range(max_rounds):
  pool=[('incumbent',best)]
  # Pack exact commuting CX through nonlinear gates; use actual pinned GTC.
  for direction in ('left','right'):
   a,r=pack_nonlinear(best,direction);stats['gtc_pack_calls']+=1;stats['gtc_pack_crossings']+=r['cx_crossings']
   b,n=commute_cancel(a);stats['gtc_cancel_calls']+=1;stats['gtc_cancel_proposed']+=n;pool.append(('pack_'+direction,b))
  a,n=commute_cancel(best);stats['gtc_cancel_calls']+=1;stats['gtc_cancel_proposed']+=n;pool.append(('commute_cancel',a))
  # Resynthesize literal schedule and best packed one (if distinct).
  p=min(pool,key=lambda z:(len(z[1]),countT(z[1]),z[0]))
  for label,x in [('literal',best),p]:
   if label!='literal'and x==best:continue
   a=linear_synth(x,stats,cache);stats['gtc_linear_schedules']+=1
   b,n=commute_cancel(a);stats['gtc_cancel_calls']+=1;stats['gtc_cancel_proposed']+=n;pool.append(('linear_'+label,b))
  options=[(l,x)for l,x in pool if len(x)<=len(best)and countT(x)<=countT(best)]
  label,g=min(options,key=lambda z:(len(z[1]),countT(z[1]),z[0]))
  if len(g)>=len(best)and countT(g)>=countT(best):rounds.append({'accepted':False,'gates':len(best),'ccx':countT(best)});break
  rounds.append({'accepted':True,'label':label,'old_gates':len(best),'new_gates':len(g),'old_ccx':countT(best),'new_ccx':countT(g)});best=g;stats['accepted_block_rounds']+=1
 return best,rounds

def load(p):
 with gzip.open(p,'rb')as f:return json.load(f)
def gzwrite(p,x):
 with gzip.GzipFile(filename='',mode='wb',fileobj=p.open('wb'),mtime=0)as f:f.write(canonical(x))

def oracle(blocks,state):
 q=state.copy()
 for b in blocks:
  ctrl=state[b['control']]
  for row,y in zip(b['rows'],b['outputs']):
   v=0
   while row:
    p=row&-row;row^=p;v^=state[b['inputs'][p.bit_length()-1]]
   q[y]^=ctrl&v
 return q

def replay(g,state):
 q=state.copy()
 for op,*w in g:
  if op=='CX':q[w[1]]^=q[w[0]]
  elif op=='CCX':q[w[2]]^=q[w[0]]&q[w[1]]
  else:raise ValueError('unsupported literal gate')
 return q

def main(tag,out,max_rounds):
 pins=pinned_sources();r1=BASE/'qos100k'/'compiler'/'output';r2=BASE/'qos-r2'/'compiler'/'output';r3=BASE/'qos-r3'/'optimizer'/'output'
 src=load(r2/f'{tag}-v3-optimized.json.gz');old=json.loads((r3/f'{tag}-checkpoint-result.json').read_bytes());assert digest(src)==old['new_best_sha256'] and old['receipt']['state']=='converged'
 blocks=json.loads((r1/f'{tag}-blocks.json').read_bytes());owners={};per=[[]for b in blocks]
 for i,b in enumerate(blocks):
  for w in [b['control'],*b['inputs'],*b['outputs']]:assert w not in owners;owners[w]=i
 assert len(owners)==src['qubits']==100000
 for g in src['gates']:
  assert g[0]in ('CX','CCX');i=owners[g[1]];assert all(owners[w]==i for w in g[1:]);per[i].append(g)
 # Source block order is explicitly checked; disjoint components could also
 # be rearranged safely, but do not alter original order on a rejected pass.
 assert [g for a in per for g in a]==src['gates']
 stats=Counter();cache={};out.mkdir(exist_ok=True,parents=True);rows=[];g=[];t=time.perf_counter_ns()
 for i,a in enumerate(per):
  y,rr=optimize_block(a,stats,cache,max_rounds=max_rounds);assert len(y)<=len(a)and countT(y)<=countT(a)
  g.extend(map(list,y));rows.append({'block':i,'source_gates':len(a),'candidate_gates':len(y),'source_ccx':countT(a),'candidate_ccx':countT(y),'rounds':rr})
  if (i+1)%100==0:print(tag,i+1,'saved',sum(z['source_gates']-z['candidate_gates']for z in rows),flush=True)
 elapsed=time.perf_counter_ns()-t
 cand={**src,'gates':g,'measure':src['measure'].copy()};assert len(g)<=len(src['gates'])and countT(g)<=countT(src['gates'])
 # Bound candidate artifact early for independent reviewer, still provisional
 # until exact proof & native replay complete.
 p=out/f'{tag}-gtc-candidate.json.gz';gzwrite(p,cand);cp=digest(cand);print(tag,'candidate',len(g),countT(g),cp,flush=True)
 cert=certify(src,cand);(out/f'{tag}-gtc-proof.json').write_bytes(canonical(cert))
 native=[]
 for seed in (202701011019,202701011020):
  rng=random.Random(seed);state=[rng.getrandbits(64)for _ in range(src['qubits'])];want=oracle(blocks,state)
  arms=[]
  for name,z in [('R4',src['gates']),('GTC',g)]:
   t=time.perf_counter_ns();actual=replay(z,state);ns=time.perf_counter_ns()-t;assert actual==want;arms.append({'label':name,'gate_replay_ns':ns,'gates':len(z)})
  native.append({'seed':seed,'lanes':64,'wire_bit_comparisons_per_arm':len(state)*64,'oracle_sha256':hashlib.sha256(b''.join(x.to_bytes(8,'little')for x in want)).hexdigest(),'arms':arms})
 outrec={'passed':True,'tag':tag,'qubits':src['qubits'],'source_sha256':digest(src),'candidate_sha256':cp,'parent_r3_chain_head':old['receipt']['chain_head'],'pinned_sources':pins,'source_gates':len(src['gates']),'candidate_gates':len(g),'source_CCX':countT(src['gates']),'candidate_CCX':countT(g),'strict_win':len(g)<len(src['gates'])or countT(g)<countT(src['gates']),'saved_gates':len(src['gates'])-len(g),'blocks':len(rows),'improved_blocks':sum(z['candidate_gates']<z['source_gates']or z['candidate_ccx']<z['source_ccx']for z in rows),'stats':dict(stats),'matrix_cache_entries':len(cache),'compiler_ns':elapsed,'proof_sha256':digest(cert),'proof_counts':cert['counts'],'native_dirty_basis_lanes_per_arm':128,'native':native,'scope':'actual pinned GTC exact CNOT resynthesis/commutation on each real frozen R4 disjoint arithmetic block, strict no-width/no-CCX regression; independent R4 ANF + direct row oracle; no universal circuit minimality or arbitrary statevector claim','block_records':rows}
 (out/f'{tag}-gtc-receipt.json').write_bytes(canonical(outrec));print(json.dumps({k:v for k,v in outrec.items()if k!='block_records'},indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('tag',choices=['primary','heldout']);p.add_argument('--out',type=Path,default=D/'output');p.add_argument('--max-rounds',type=int,default=2);a=p.parse_args();assert 1<=a.max_rounds<=4;main(a.tag,a.out,a.max_rounds)
