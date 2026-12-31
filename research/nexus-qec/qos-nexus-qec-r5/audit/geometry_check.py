"""Independent geometry and measured model audit; replay actual source circuits."""
from pathlib import Path
import sys,json,hashlib
from collections import defaultdict,deque,Counter
import numpy as np
import stim,pymatching
from model import HERE,ROOT,req,sha
sys.path.insert(0,str(ROOT/'qos-nexus-qec-r3/audit'))
from core import css,dot
# Actual producer source used solely to reconstruct its public circuit; independent
# geometric algebra, schedule/noise census and measurement replay below.
g=ROOT/'qos-nexus-qec-r5/geometry';sys.path.insert(0,str(g))
from toric import circuit
def check_geometry(row):
 d=row['d'];n=d*d;hx=[];hz=[]
 for y in range(d):
    for x in range(d):
      z=sum(1<<(((x+i)%d)+d*((y+j)%d))for i,j in ((0,0),(0,1),(1,0),(1,1)))
      (hx if (x+y)%2==0 else hz).append(z)
 req(hx==row['hx']and hz==row['hz'],'checkerboard source masks')
 a=css(n,hx,hz,row['logical_x'],row['logical_z']);req(a['k']==row['k']==2,'CSS rank')
 # Independent all-pairs shortest cycle nontrivial homology on lifted graph.
 for name,H,L in ('X',hz,row['logical_z']),('Z',hx,row['logical_x']):
    graph=defaultdict(list)
    for i in range(n):
      u,v=[j for j,h in enumerate(H)if h>>i&1]
      l=sum(((m>>i)&1)<<j for j,m in enumerate(L))
      for x,y in ((u,v),(v,u)):
        for t in range(4):graph[4*x+t].append(4*y+(t^l))
    best=n
    for i in range(len(H)):
      dist={4*i:0};todo=deque([4*i])
      while todo:
        u=todo.popleft()
        if u//4==i and u%4:best=min(best,dist[u]);break
        for v in graph[u]:
          if v not in dist:dist[v]=dist[u]+1;todo.append(v)
    req(best==row['distance'][name]==d,'homology distance')
 return dict(d=d,**a,distance=d)
def run():
 p=g/'runs.json';r=json.loads(p.read_bytes());rows=[check_geometry(x)for x in r['geometry']]
 selected=[]
 for a in r['runs']:
    d,b,prob,kind,rounds=a['d'],a['basis'],float(a['p']),a['kind'],a['rounds']
    # Audit every actual circuit fingerprint/operation census; replay frozen p=.001
    # low and high distance samples with independent decode call and hashes.
    if kind=='rotated_planar':
      c=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=rounds,after_clifford_depolarization=prob,before_round_data_depolarization=prob,before_measure_flip_probability=prob,after_reset_flip_probability=prob)
    else:c=circuit(d,b,prob,rounds)
    req(hashlib.sha256(str(c).encode()).hexdigest()==a['circuit_sha256'],'source circuit')
    dem=c.detector_error_model(decompose_errors=True);req(hashlib.sha256(str(dem).encode()).hexdigest()==a['dem_sha256'],'DEM')
    req(len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False))==a['graphlike_circuit_distance']==d,'distance')
    count=Counter()
    for ins in c.flattened():
      name=ins.name;t=ins.targets_copy()
      if name in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS','TICK'):continue
      count[name]+=len(t)//(2 if name in ('CX','DEPOLARIZE2')else 1)
    req(dict(count)==a['noise_and_gate_counts'],'operation counts')
    req(len(c.get_final_qubit_coordinates())==a['physical'] and c.num_observables==a['logical_lanes'],'physical lane accounting')
    row=dict(d=d,basis=b,p=str(prob),kind=kind,circuit_sha256=a['circuit_sha256'],counts=dict(count),physical=a['physical'],logical_lanes=a['logical_lanes'],graphlike_distance=d,replayed=False)
    if prob==.001 and d in (4,8):
      m=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
      s,o=c.compile_detector_sampler(seed=a['seed']).sample(a['shots'],separate_observables=True,bit_packed=True)
      pred=m.decode_batch(s,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)
      hx=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
      req([hx(s),hx(o),hx(pred)]==[a['syndrome_sha256'],a['actual_observation_sha256'],a['prediction_sha256']],'sample hashes')
      e=np.unpackbits(o^pred,axis=1,bitorder='little')[:,:c.num_observables]
      req(int(e.any(axis=1).sum())==a['block']['failures']and [int(e[:,j].sum())for j in range(c.num_observables)]==[x['failures']for x in a['lanes']],'sample counts')
      row.update(replayed=True,actual_shots=a['shots'],block_failures=a['block']['failures'],all_sample_hashes_equal=True)
    selected.append(row)
 out=dict(passed=True,producer_receipt_sha256=sha(p),geometry=rows,all_circuit_fingerprints_and_counts=len(selected),native_shots_replayed=sum(x.get('actual_shots',0)for x in selected),rows=selected,scope='Separate geometry study: identical per Clifford depolarization, resets/readouts, and data per-round noise; NOT original R4 per-idle-tick model. Actual two toric logical lanes and block union checked; graphlike circuit distance is finite lower criterion, not arbitrary coherent or physical hardware advantage. Sample frequencies not ultra-rare target guarantee.')
 (HERE/'geometry-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':run()
