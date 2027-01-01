"""Finite exact outward weighted closed-cycle bound for two-parity toric projection."""
from pathlib import Path
import sys,math,json,hashlib,time,collections,random
from fractions import Fraction as F
import numpy as np
sys.set_int_max_str_digits(0)
P=Path(__file__).parent;R=P.parent;sys.path.insert(0,str(R/'core'))
import joint,projection
import pymatching
B=F(101,100);D=10**7;S=10**12;DEN=15000

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ceil(q,s):return (q.numerator*s+q.denominator-1)//q.denominator

def edges_from(q,rows):
 keys=sorted(q);idx={k:i for i,k in enumerate(keys)};ct=[collections.Counter()for _ in keys]
 for row in rows:
  for k,v in row.items():ct[idx[k]][v]+=1
 out=[]
 for (uv,tag),num,hist in zip(keys,(q[k]for k in keys),ct):
  p=F(num,DEN);assert p<F(1,2)
  assert sum(k*n for k,n in hist.items())==num
  no=math.prod((F(DEN-k,DEN)**n for k,n in hist.items()),start=F(1));occ=1-no;assert occ<=p
  w=max(1,round(math.log(float((1-p)/p))/(2*math.log(1.01))));a=B**w;factor=(1-occ)/a+occ*a;top=ceil(factor,D)
  assert F(top,D)>=factor and top<D
  out.append((*uv,tag,num,w,top))
 assert len({(u,v)for u,v,*_ in out})==len(out)
 return out

def cover_distance(n,edges):
 adj=[[]for _ in range(n)]
 for u,v,t,*_ in edges:adj[u].append((v,t));adj[v].append((u,t))
 best=n
 for a in range(n):
  todo=collections.deque([(a,0,0)]);seen={(a,0)}
  while todo:
   u,t,w=todo.popleft()
   if u==a and t:best=min(best,w);break
   for v,k in adj[u]:
    z=(v,t^k)
    if z not in seen:seen.add(z);todo.append((*z,w+1))
 return best

def walk(n,edges,K):
 # A state is (actual start vertex, accumulated tag, last directed edge).
 # The state is scaled outward; exact integer additions and products.
 uv=np.array([(u,v)for u,v,*_ in edges],np.int64);src=uv.reshape(-1);dst=uv[:,::-1].reshape(-1);rev=np.arange(len(src))^1
 tags=np.repeat(np.array([e[2]for e in edges],np.int64),2);weights=np.repeat(np.array([e[-1]for e in edges],np.int64),2)
 sums=np.bincount(src,weights=weights,minlength=n).astype(np.int64);assert np.all(sums<100*D)
 # independently recompute exact integer weighted degree
 assert list(sums)==[sum(int(weights[j])for j in range(len(src))if src[j]==i)for i in range(n)]
 r=F(int(max(sums[dst]-weights[rev])),D);assert r<1
 # all starts, no symmetry reduction. Initialize exact upward scaled edge factor.
 assert int(weights.max())*S+D<2**63
 a=np.zeros((n,4,len(src)),np.int64);a[src,tags,np.arange(len(src))]=(weights*S+D-1)//D
 assert n*int(sums.max())*(S//D+1)<2**62
 total=F(0);terms=[];closed_nonzero=np.arange(n)[:,None]==dst[None,:]
 for k in range(1,K+1):
  assert int(a.max())*a.size<2**63
  mass=int(a[:,1:,:][np.broadcast_to(closed_nonzero[:,None,:],(n,3,len(src)))].sum(dtype=np.int64));assert mass>=0
  # Each simple nonzero homology cycle of k edges appears 2k times.
  m=F(mass,2*k*S);total+=m;terms.append([k,str(m)])
  if k==K:break
  # aggregate by last arrival node, remove immediately reversed arc; tag permute
  agg=np.zeros((n,4,n),np.int64)
  for v in range(n):agg[:,:,v]=a[:,:,dst==v].sum(axis=2,dtype=np.int64)
  nxt=agg[:,:,src]-a[:,:,rev];assert nxt.min()>=0
  z=nxt[:,np.arange(4)[:,None]^tags[None,:],np.arange(len(src))[None,:]]
  assert int(z.max())*int(weights.max())+D<2**63
  a=(z*weights[None,None,:]+D-1)//D
 # True unrounded tail <= terminal upper mass * geometric continuation.
 # No 2k discount here (safe).
 frontier=F(int(a.sum(dtype=np.int64)),S);tail=frontier*r/(1-r)
 return dict(steps=K,state_scale=S,weight_scale=D,row_norm=str(r),finite_upper=str(total),frontier_upper=str(frontier),tail_upper=str(tail),cycle_upper=str(min(F(1),total+tail)),raw_cycle_upper=str(total+tail),terms=terms)

def check_decoder(c,edges,ids,rows,seed):
 # All edge signatures, integer decoding, and actual noisy sample. Matching
 # graph includes both parity observables explicitly; no edge merge allowed.
 mat=pymatching.Matching();N=len(ids)
 for u,v,t,num,w,top in edges:mat.add_edge(u,v,fault_ids={j for j in range(2)if t>>j&1},weight=w)
 assert mat.num_detectors==N and mat.num_fault_ids==2 and mat.num_edges==len(edges)
 ds=np.zeros((len(edges),N),np.uint8);obs=np.zeros((len(edges),2),np.uint8)
 for i,(u,v,t,*_)in enumerate(edges):ds[i,u]=ds[i,v]=1;obs[i]=[t&1,t>>1]
 pred=mat.decode_batch(ds);bad=int(np.any(pred!=obs,axis=1).sum());assert not bad
 sy,actual=c.compile_detector_sampler(seed=seed).sample(32768,separate_observables=True);pr=mat.decode_batch(sy[:,ids]);fails=np.any(pr!=actual,axis=1)
 # Negative check: both parities observable, distinct logical tags cannot be dropped.
 assert any(t==1 for _,_,t,*_ in edges)and any(t==2 for _,_,t,*_ in edges)
 return dict(actual_unique_edge_tests=len(edges),single_edge_failures=bad,actual_projected_block_shots=len(sy),actual_projected_block_failures=int(fails.sum()),actual_projected_lane_failures=(pr!=actual).sum(axis=0).tolist(),seed=seed,projected_transcript_sha256=hashlib.sha256(sy[:,ids].tobytes()+actual.tobytes()+pr.tobytes()).hexdigest())

def run(d,b,K):
 start=time.monotonic();src=joint.toric.circuit(d,b,0,d).without_noise();ideal=joint.optimize(src);joint.schedule.P=.001;c,census=joint.schedule.noisy(ideal);q,ids,info,locs=projection.project_locations(c);es=edges_from(q,locs);dist=cover_distance(len(ids),es);assert dist==d
 decoder=check_decoder(c,es,ids,locs,174761+d*10+(b=='z'));bound=walk(len(ids),es,K)
 # All actual single-location alternatives project to no edge or one edge. Since every unique edge is corrected, physical location count tail is an independent fallback rigorous bound.
 n=sum(info['categorical_location_counts'].values());q0=F(999,1000)**n;single=n*F(1,1000)*F(999,1000)**(n-1);fallback=1-q0-single
 best=min(F(bound['cycle_upper']),fallback)
 return dict(passed=True,basis=b,distance=d,modeled_physical=2*d*d,logical_lanes=2,physical_location_census=census,projection=info,graph_vertices=len(ids),graph_edges=len(es),graph=es,selected_detector_ids=ids,exact_nonzero_homology_walk_distance=dist,circuit_sha256=joint.sha(c),decoder=decoder,bound=bound,location_count=n,single_fault_fallback_upper=str(fallback),per_block_both_logicals_upper=str(best),display=float(best),seconds=round(time.monotonic()-start,6))
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--distance',type=int,default=4);ap.add_argument('--steps',type=int,default=80);args=ap.parse_args();rows=[]
 for b in 'xz':
  row=run(args.distance,b,args.steps);rows.append(row);print(args.distance,b,row['display'],row['bound']['raw_cycle_upper'][:120],row['decoder'],flush=True)
  (P/f'd{args.distance}.json').write_text(json.dumps(dict(passed=True,rows=rows,scope='Actual native periodic projected integer-weight MWPM, independent categorical physical locations; rigorous upper bound both logical parity outcomes per basis, no physical hardware or full-correlated-decoder claim.'),sort_keys=True,indent=2)+'\n')
