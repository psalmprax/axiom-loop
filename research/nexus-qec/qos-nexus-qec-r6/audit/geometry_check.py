"""Independent HNF geometry algebra and software sample replay."""
from pathlib import Path
import sys,json,hashlib
from collections import defaultdict,deque
import numpy as np
import stim,pymatching
HERE=Path(__file__).parent;ROOT=HERE.parents[1];G=ROOT/'qos-nexus-qec-r6/geometry'
sys.path.insert(0,str(ROOT/'qos-nexus-qec-r5/audit'))
from joint_check import native
from extraction_check import noisify
sys.path.insert(0,str(ROOT/'qos-nexus-qec-r3/audit'))
from core import rank,dot
sys.path.insert(0,str(G))
from lattice import Geometry
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,msg):
 if not v:raise ValueError(msg)
def verify_geometry(c):
 w,h,s=c['w'],c['h'],c['s'];n=w*h
 # Independent direct quotient via floor rather than producer class graph.
 checks=[[],[]]
 def index(x,y):
  b=y//h;return ((x-b*s)%w)+w*(y%h)
 for y in range(h):
  for x in range(w):
   ids={index(x+i,y+j)for i,j in ((0,0),(1,0),(0,1),(1,1))}
   req(len(ids)==4,'degenerate face')
   checks[(x+y)%2].append(sum(1<<z for z in ids))
 req(checks==c['checks'],'actual quotient checks')
 hx,hz=checks;lx,lz=c['logical_masks'];rx,rz=len(rank(hx)),len(rank(hz))
 req(n-rx-rz==2==c['k'] and [rx,rz]==c['rank'],'CSS dimensions')
 req(not any(dot(a,b)for a in hx for b in hz),'commutation')
 req(not any(dot(a,b)for a in lx for b in hz)and not any(dot(a,b)for a in lz for b in hx),'logical check')
 req(len(rank(hx+lx))==rx+2 and len(rank(hz+lz))==rz+2,'independent logical bases')
 pair=[[dot(a,b)for b in lz]for a in lx];req(pair==c['pairing']and ((pair[0][0]*pair[1][1])^(pair[0][1]*pair[1][0]))==1,'nonsingular logical pairing')
 dist=[]
 for H,L in ((hx,lx),(hz,lz)):
   # error of opposite type relative to checks H; use logical observable
   # masks L to independently define lifted graph winding without any source
   # seam coordinates. The shortest nontrivial homology closed walk, by
   # graph cycle decomposition, equals minimal nontrivial kernel support.
   adj=defaultdict(list)
   for j in range(n):
    u,v=[i for i,a in enumerate(H)if a>>j&1]
    t=sum(((a>>j)&1)<<i for i,a in enumerate(L))
    for x,y in ((u,v),(v,u)):
     for z in range(4):adj[4*x+z].append(4*y+(z^t))
   best=n
   for i in range(len(H)):
    a=4*i;todo=deque([a]);ds={a:0}
    while todo:
     k=todo.popleft()
     if k//4==i and k%4:best=min(best,ds[k]);break
     for z in adj[k]:
      if z not in ds:ds[z]=ds[k]+1;todo.append(z)
   dist.append(best)
 req(dist==c['distance'],'logical distance')
 req(c['physical']==2*n and c['physical_per_lane']==n,'footprint')
 return dict(w=w,h=h,s=s,data=n,rank=[rx,rz],logical=2,distance=dist,pairing=pair)
def verify_row(r):
 cfg=r['config'];twisted=cfg['kind']=='twisted_periodic';dist=r['distance'];rows=[]
 if twisted:
    c=verify_geometry(r['geometry_certificate']);g=Geometry(cfg['w'],cfg['h'],cfg['s']);req(g.certificate()==r['geometry_certificate'],'producer geometry cert')
 else:c={'distance':[dist,dist],'logical':2,'physical_per_lane':2*dist*dist-1}
 for row in r['rows']:
    b=row['basis'];prob=float(row['p']);rounds=cfg['rounds']
    src=g.circuit(b,rounds)if twisted else native(stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=dist,rounds=rounds).flattened(),rounds)
    a,counts=noisify(src,prob);dem=a.detector_error_model(decompose_errors=True)
    req(hashlib.sha256(str(a).encode()).hexdigest()==row['circuit_sha256'] and hashlib.sha256(str(dem).encode()).hexdigest()==row['dem_sha256'],'source circuit/DEM')
    req(len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False))==row['circuit_graphlike_distance']>=dist,'distance')
    blocks=1 if twisted else 2
    res=dict(physical_qubits=blocks*len(a.get_final_qubit_coordinates()),physical_per_logical=blocks*len(a.get_final_qubit_coordinates())//2,logical_lanes=2,rounds=rounds,gate_1q_locations=counts['gate_1q_locations']*blocks,gate_2q_locations=counts['gate_2q_locations']*blocks,idle_tick_locations=counts['idle_tick_locations']*blocks,readout_locations=counts['readout_locations']*blocks,reset_locations=counts['reset_locations']*blocks,ticks=counts['ticks'])
    req(res==r['resources'],'actual resource census')
    m=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True);errs=[]
    for t in row['transcripts']:
      s,o=a.compile_detector_sampler(seed=t['seed']).sample(row['shots'],separate_observables=True,bit_packed=True)
      pred=m.decode_batch(s,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True);he=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
      req((he(s),he(o),he(pred))==(t['syndrome_sha256'],t['observation_sha256'],t['prediction_sha256']),'actual sample hash')
      errs.append(np.unpackbits(o^pred,axis=1,bitorder='little')[:,:a.num_observables])
    e=np.concatenate(errs,axis=1);req(e.shape==(row['shots'],2)and int(e.any(axis=1).sum())==row['fails']and e.sum(axis=0).tolist()==row['lane_fails'],'actual block/lane outcomes')
    rows.append(dict(basis=b,p=row['p'],shots=row['shots'],fails=row['fails'],actual_samples_replayed=row['shots']*blocks,raw_hashes_match=True))
 req(r['empirical_error']=={'fails':sum(x['fails']for x in rows),'shots':sum(x['shots']for x in rows)},'aggregate empirical counts')
 return dict(config=cfg,geometry=c,resources=r['resources'],actual_samples_replayed=sum(x['actual_samples_replayed']for x in rows),rows=rows)
def main():
 f=G/'study.json';r=json.loads(f.read_text());rows=[verify_row(x)for x in r['rows']]
 # Additional actual d9 HNF code independent distance even if not in shot study.
 d9=verify_geometry(Geometry(82,1,9).certificate())
 result=dict(passed=True,producer_receipt_sha256=sha(f),geometry_source_sha256=sha(G/'lattice.py'),rows=rows,extra_d9_geometry=d9,actual_native_samples_replayed=sum(x['actual_samples_replayed']for x in rows),scope='Actual same-distance two-lane comparisons, 8 rounds, native X reset/readout, explicit per-operation/idle/reset/readout model, separate X/Z and p=.001/.005. Finite empirical software samples only; no target or hardware assertion.')
 (HERE/'geometry-independent.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
