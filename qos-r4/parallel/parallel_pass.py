"""Deterministic exclusive support-component optimization for arbitrary dirty classical regions."""
from __future__ import annotations
from pathlib import Path
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import hashlib,json,os,sys,time
ROOT=Path(__file__).resolve().parents[2]
PINS={'qos-r3/optimizer/semantic_proof.py':'5ced8ce7ea282b4737684d4d0b690c8b18501491b000f21bf57b48957006e65e','qos-r3/local/disjoint_cancel.py':'720bd6bb7011166880cf5cedd49aa345e7b569d39458d03397a9fdc222a2316a','qos-r2/compiler/optimizer.py':'6f0bef614aa7c990d5360fd8d458bf2a48809540737f919139c570cd724e957f','qos-r2/compiler/optimizer_v2.py':'faf9d8780874437743e03e12b5174b35373ed8c4b7f7a43a5df3e5cce840b81a','qos-r2/compiler/optimizer_v3.py':'6dfa9216d83ab8e305d47c0b4f3a2ecb012f30239cbef389780602f53af90747'}
class Refusal(ValueError):pass
def require(v,msg):
 if not v:raise Refusal(msg)
def check_pins():
 for p,h in PINS.items():
  f=ROOT/p;require(f.is_file()and hashlib.sha256(f.read_bytes()).hexdigest()==h,'dependency pin mismatch '+p)
check_pins()
sys.path[:0]=[str(ROOT/'qos-r3/optimizer'),str(ROOT/'qos-r3/local'),str(ROOT/'qos-r2/compiler')]
from semantic_proof import validate,verify,metric,strict_pareto,CLASSICAL,digest
from optimizer_v3 import optimize
from disjoint_cancel import reduce as disjoint_reduce
MAX_WORKERS=4
MAX_JOBS=100000
MAX_OWNER_GATES=20000
MAX_OWNER_WIRES=512
def ir(n,gates):return dict(version='qos.circuit.v1',qubits=n,gates=gates,measure=[])
def support(gates):return sorted({q for g in gates for q in g[1:]})
def partition(circuit):
 """Maximal classical segments; within each, exact support components."""
 validate(circuit);jobs=[];barriers=[];g=circuit['gates'];begin=0;segment=0
 def segment_jobs(begin,end,seg):
  parent={}
  def find(x):
   if x not in parent:parent[x]=x
   while x!=parent[x]:parent[x]=parent[parent[x]];x=parent[x]
   return x
  for i in range(begin,end):
   w=g[i][1:];a=find(w[0])
   for v in w[1:]:
    b=find(v)
    if a!=b:parent[max(a,b)]=min(a,b);a=min(a,b)
  groups=defaultdict(list)
  for i in range(begin,end):groups[find(g[i][1])].append(i)
  for indices in sorted(groups.values(),key=lambda x:x[0]):
   gates=[g[i]for i in indices];w=support(gates)
   job=dict(owner=len(jobs),segment=seg,indices=indices,wires=w,source_sha256=digest(gates),gates=gates)
   jobs.append(job)
 for i,x in enumerate(g):
  if x[0]not in CLASSICAL:
   segment_jobs(begin,i,segment);barriers.append(dict(index=i,gate=x,segment=segment));segment+=1;begin=i+1
 segment_jobs(begin,len(g),segment);require(len(jobs)<=MAX_JOBS,'owner count cap')
 return dict(source_sha256=digest(circuit),jobs=jobs,barriers=barriers)
def key(g):
 op,*w=g
 return (op,*sorted(w)) if op=='SWAP'else(op,*sorted(w[:2]),w[2])if op=='CCX'else tuple(g)
def commute(a,b):
 # For classical XOR-target gates, same writes commute when neither target
 # controls the other. SWAP has two writes, conservatively disjoint only.
 if a[0]=='I'or b[0]=='I':return True
 if a[0]=='SWAP'or b[0]=='SWAP':return not set(a[1:])&set(b[1:])
 return a[-1]not in b[1:-1]and b[-1]not in a[1:-1]
def cancel_commuting(gates,cap=128):
 out=[]
 for g in gates:
  if g[0]=='I':continue
  matched=False
  for j in range(len(out)-1,max(-1,len(out)-cap-1),-1):
   h=out[j]
   if key(g)==key(h):out.pop(j);matched=True;break
   if not commute(g,h):break
  if not matched:out.append(g)
 return out
def local_candidate(job):
 """Worker owns only the renamed exact component; no shared state writes."""
 w=job['wires'];g=job['gates'];source=job['source_sha256'];owner=job['owner']
 if len(g)>MAX_OWNER_GATES or len(w)>MAX_OWNER_WIRES:
  return dict(owner=owner,source_sha256=source,gates=g,policy='identity_cap')
 coord={q:i for i,q in enumerate(w)};local=[[x[0],*(coord[q]for q in x[1:])]for x in g];src=ir(len(w),local);pool=[('identity',local)]
 # Prior rank and inverse-cancellation repertoire, plus exact commuting
 # involution cancellation in owner-limited local coordinates.
 pool.append(('commute_cancel',cancel_commuting(local)))
 pool.append(('disjoint_cancel',disjoint_reduce(src)['circuit']['gates']))
 aug=optimize(len(w),local,deep=False)['gates'];pool.append(('rank_refeed',aug));pool.append(('rank_then_commute',cancel_commuting(aug)))
 # Only candidates independently checked within worker and strictly Pareto
 # better can be selected. A separate parent independently verifies again.
 best=('identity',local)
 for label,gg in pool[1:]:
  if strict_pareto(metric(ir(len(w),best[1])),metric(ir(len(w),gg))):
   verify(src,ir(len(w),gg));best=label,gg
 out=[[x[0],*(w[q]for q in x[1:])]for x in best[1]]
 return dict(owner=owner,source_sha256=source,gates=out,policy=best[0])
def _batch(group):
 check_pins();t=time.monotonic();out=[local_candidate(x)for x in group]
 rss=None
 try:
  import resource
  rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin'else 1024)
 except ImportError:pass
 return dict(results=out,pid=os.getpid(),seconds=round(time.monotonic()-t,6),peak_rss_bytes=rss)
def verify_merge(circuit,plan,results):
 """Reconstruct exclusive plan independently; reject forged worker output."""
 require(digest(plan)==digest(partition(circuit)),'plan/ownership mismatch')
 jobs=plan['jobs'];require(type(results)is list and len(results)==len(jobs),'missing/duplicate worker result')
 by={}
 for r in results:
  require(type(r)is dict and set(r)=={'owner','source_sha256','gates','policy'}and type(r['owner'])is int and 0<=r['owner']<len(jobs)and r['owner']not in by,'duplicate or invalid owner')
  by[r['owner']]=r
 # Independent ownership/coverage check: exact index partition, component
 # wire sets disjoint in each opaque segment. Cross-segment overlap permitted.
 cover=set();seen=defaultdict(set);replacement={};removed=set();pol=Counter();proofs=[]
 for job in jobs:
  owner=job['owner'];r=by[owner];inds=job['indices'];w=set(job['wires'])
  require(not cover.intersection(inds)and not seen[job['segment']].intersection(w),'overlapping source ownership')
  cover.update(inds);seen[job['segment']].update(w)
  require(r['source_sha256']==job['source_sha256'],'worker source mismatch')
  require(type(r['policy'])is str and r['policy']in ('identity','identity_cap','commute_cancel','disjoint_cancel','rank_refeed','rank_then_commute'),'unknown worker policy')
  require(type(r['gates'])is list,'worker gates malformed')
  src=ir(circuit['qubits'],job['gates']);cand=ir(circuit['qubits'],r['gates']);validate(cand)
  require(all(x[0]in CLASSICAL for x in r['gates'])and set(support(r['gates']))<=w,'cross-owner, opaque or out-of-support gate')
  if src==cand:require(r['policy']in ('identity','identity_cap'),'noncanonical identity result')
  else:
   require(r['policy']not in ('identity','identity_cap'),'changed result labeled identity')
   require(strict_pareto(metric(src),metric(cand)),'non-Pareto worker candidate')
   proof=verify(src,cand);proofs.append(dict(owner=owner,source=job['source_sha256'],candidate=digest(r['gates']),anf_sha256=proof['anf_sha256']))
   replacement[inds[0]]=r['gates'];removed.update(inds)
  pol[r['policy']]+=1
 barriers={x['index']for x in plan['barriers']}
 require(not cover.intersection(barriers)and len(cover)+len(barriers)==len(circuit['gates']),'source coverage gap')
 out=[]
 for i,g in enumerate(circuit['gates']):
  if i in replacement:out.extend(replacement[i])
  elif i not in removed:out.append(g)
 candidate={**circuit,'gates':out,'measure':circuit['measure'].copy()}
 require(candidate==circuit or strict_pareto(metric(circuit),metric(candidate)),'merge cost regression')
 # Complete independent global ANF and opaque barrier order replay.
 whole=verify(circuit,candidate)
 return dict(circuit=candidate,proof=whole,owner_proofs=proofs,policies=dict(sorted(pol.items())),changed_owners=len(proofs),source_coverage=len(cover),opaque_barriers=len(barriers))
def run(circuit,workers=1):
 require(type(workers)is int and 1<=workers<=MAX_WORKERS,'worker limit');check_pins();t=time.monotonic();plan=partition(circuit);partition_s=time.monotonic()-t
 # Deterministic LPT assignment to bounded batches. Exactly one worker
 # receives any owner. A batch may process multiple exclusive components.
 k=min(workers,max(1,len(plan['jobs'])));groups=[[]for _ in range(k)];load=[0]*k
 for job in sorted(plan['jobs'],key=lambda x:(-len(x['gates']),x['owner'])):
  i=min(range(k),key=lambda j:(load[j],j));groups[i].append(job);load[i]+=len(job['gates'])
 t=time.monotonic()
 try:
  if k==1:batches=[_batch(groups[0])]
  else:
   with ProcessPoolExecutor(max_workers=k,mp_context=mp.get_context('spawn'))as pool:
    batches=list(pool.map(_batch,groups))
 except Exception as e:raise Refusal('worker failed; no merge committed')from e
 worker_s=time.monotonic()-t;t=time.monotonic()
 merged=verify_merge(circuit,plan,[x for b in batches for x in b['results']]);merge_s=time.monotonic()-t
 return dict(circuit=merged['circuit'],receipt=dict(passed=True,source_sha256=plan['source_sha256'],candidate_sha256=digest(merged['circuit']),owners=len(plan['jobs']),exclusive_assignment_sha256=digest([[x['owner']for x in g]for g in groups]),actual_worker_processes=len({b['pid']for b in batches}),requested_workers=workers,worker_pids=sorted({b['pid']for b in batches}),workers_peak_rss_bytes=[b['peak_rss_bytes']for b in batches],partition_seconds=round(partition_s,6),worker_seconds=round(worker_s,6),verification_seconds=round(merge_s,6),wall_seconds=round(partition_s+worker_s+merge_s,6),workload_per_batch=load,source_metric=metric(circuit),candidate_metric=metric(merged['circuit']),changed_owners=merged['changed_owners'],policies=merged['policies'],coverage=merged['source_coverage'],opaque_barriers=merged['opaque_barriers'],owner_proof_sha256=digest(merged['owner_proofs']),independent_global_proof=merged['proof'],dependency_pins=PINS,scope='arbitrary dirty classical gates only; exact support-disjoint ownership and opaque barriers, no shared worker writes or arbitrary quantum reordering'))
def transform(circuit):
 return run(circuit,workers=min(MAX_WORKERS,max(1,os.cpu_count()or 1)))['circuit']
