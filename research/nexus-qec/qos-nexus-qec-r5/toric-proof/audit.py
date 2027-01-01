"""Independent Stim per-location projection, scalar walk DP, and graph-matching cost tests."""
from pathlib import Path
import sys,json,collections,random,hashlib,time
from fractions import Fraction as F
import numpy as np
from bound import P,R,D,S,edges_from,walk,joint,projection
import networkx as nx
import pymatching

def explain(c,q,rows,ids):
 selected={v:i for i,v in enumerate(ids)};other=collections.defaultdict(collections.Counter);dom={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15}
 for e in c.explain_detector_error_model_errors():
  ts=[t.dem_target for t in e.dem_error_terms];ds=tuple(sorted(selected[t.val]for t in ts if t.is_relative_detector_id()and t.val in selected));tag=0
  for t in ts:
   if t.is_logical_observable_id():tag^=1<<t.val
  if not ds:assert tag==0;continue
  assert len(ds)==2
  for loc in e.circuit_error_locations:
   it=loc.instruction_targets;f=loc.stack_frames;assert len(f)==1
   n=2 if it.gate=='DEPOLARIZE2'else 1;k=(f[0].instruction_offset,it.target_range_start//n);other[k][ds,tag]+=15//dom[it.gate]
 keys=[]
 for i in range(len(c)-1,-1,-1):
  ins=c[i]
  if ins.name in dom:
   n=2 if ins.name=='DEPOLARIZE2'else 1
   keys.extend((i,j)for j in range(len(ins.targets_copy())//n))
 assert len(keys)==len(rows);assert set(other)<=set(keys)
 assert all(dict(other[k])==r for k,r in zip(keys,rows))
 return len(keys),sum(bool(r)for r in rows)

def scalar(n,edges,K):
 adj=[[]for _ in range(n)];arcs=[]
 for u,v,t,_,_,w in edges:
  i=len(arcs);arcs.extend([(u,v,t,w),(v,u,t,w)]);adj[u].append(i);adj[v].append(i+1)
 masses=[0]*K;front=0
 for s in range(n):
  a={(i,t):(w*S+D-1)//D for i in adj[s] for u,v,t,w in [arcs[i]]}
  for k in range(K):
   masses[k]+=sum(v for (i,t),v in a.items()if arcs[i][1]==s and t)
   if k+1==K:break
   b=collections.Counter()
   for (i,t),v in a.items():
    for j in adj[arcs[i][1]]:
     if j!=i^1:b[j,t^arcs[j][2]]+=v
   a={key:(v*arcs[key[0]][3]+D-1)//D for key,v in b.items()}
  front+=sum(a.values())
 return [[k+1,str(F(v,2*(k+1)*S))]for k,v in enumerate(masses)],F(front,S)

def matching_check(n,edges):
 mat=pymatching.Matching();g=nx.Graph();tags={}
 for u,v,t,_,w,_ in edges:
  mat.add_edge(u,v,fault_ids={j for j in range(2)if t>>j&1},weight=w);g.add_edge(u,v,weight=w);tags[tuple(sorted((u,v)))]=t
 rng=random.Random(74142);tests=0;tie_discord=0
 for z in range(128):
  sy=np.zeros(n,np.uint8)
  for j in rng.sample(range(len(edges)),rng.randint(1,8)):
   u,v,*_=edges[j];sy[u]^=1;sy[v]^=1
  a=list(map(int,np.flatnonzero(sy)));pairs=nx.Graph();pairs.add_nodes_from(a)
  for i,u in enumerate(a):
   for v in a[i+1:]:pairs.add_edge(u,v,weight=nx.shortest_path_length(g,u,v,weight='weight'))
  m=nx.min_weight_matching(pairs);ref=sum(pairs[u][v]['weight']for u,v in m)
  got=mat.decode_to_edges_array(sy);cost=sum(g[int(u)][int(v)]['weight']for u,v in got);assert cost==ref
  check=sy.copy();t=0
  for u,v in got:check[u]^=1;check[v]^=1;t^=tags[tuple(sorted((int(u),int(v))))]
  assert not check.any();prediction,weight=mat.decode(sy,return_weight=True);assert weight==ref;tie_discord+=int(list(prediction)!=[t&1,t>>1]);tests+=1
 return dict(tests=tests,minimum_weight_tie_interface_parity_differences=tie_discord)

def run():
 records=[]
 for d in (4,6):
  for b in 'xz':
   c,_=joint.schedule.noisy(joint.optimize(joint.toric.circuit(d,b,0,d).without_noise()));q,ids,info,rows=projection.project_locations(c);es=edges_from(q,rows);a,nonzero=explain(c,q,rows,ids);record=dict(distance=d,basis=b,actual_all_locations_compared=a,actual_nonzero_locations=nonzero,independent_matching_checks=matching_check(len(ids),es))
   if d==4:
    terms,front=scalar(len(ids),es,12);v=walk(len(ids),es,12);assert terms==v['terms'] and front==F(v['frontier_upper']);record['scalar_dp_steps']=12;record['scalar_dp_all_starts']=len(ids)
   records.append(record);print(record,flush=True)
 (P/'audit.json').write_text(json.dumps(dict(passed=True,scope='Independent Stim explanation for every physical categorical location incl zeros; scalar Python recurrence cross-check; independent NetworkX shortest-pair MWPM objective and correction parity replay.',rows=records),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
