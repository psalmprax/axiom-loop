"""Fresh actual pinned noisy surface-memory circuit shots, one complete 521985-block outer tile."""
from pathlib import Path
import sys,json,hashlib,time,numpy as np
D=Path(__file__).parent;R=D.parent.parent.parent
sys.path.insert(0,str(R/'qos-nexus-qec-r3/circuit/deps'))
sys.path.insert(0,str(R/'qos-nexus-qec-r2/circuit'))
sys.path.insert(0,str(R/'qos-nexus-qec-r4/circuit'))
sys.path.insert(0,str(R/'qos-nexus-qec-r5/extraction'))
from schedule import optimized_circuit
from projected_decoder import matching,pack_project
B=521985
for b in 'xz':
 g=json.load(open(R/f'qos-nexus-qec-r5/certificate/optimized-graph-{b}13.json'));c,counts=optimized_circuit(b,13)
 assert hashlib.sha256(str(c).encode()).hexdigest()==g['circuit_sha256'] and counts==json.loads((R/f'qos-nexus-qec-r5/certificate/optimized-{b}13.json').read_text())['physical_location_census']
 m=matching(g);seed=2027010301+(b=='z');s=c.compile_detector_sampler(seed=seed)
 h=hashlib.sha256();o=hashlib.sha256();p=hashlib.sha256();e=hashlib.sha256();bad=0;begin=time.perf_counter_ns()
 with (D/f'pilot-{b}-errors.bin').open('wb')as f:
  for i in range(0,B,4096):
   ds,obs=s.sample(min(4096,B-i),separate_observables=True,bit_packed=True)
   a=pack_project(ds,g['selected_detector_ids']);pred=m.decode_batch(a,bit_packed_shots=True,bit_packed_predictions=True)
   err=(pred[:,0]^obs[:,0]).astype(np.uint8);assert max(err)<=1
   f.write(err.tobytes());bad+=int(err.sum());h.update(a.tobytes());o.update(obs.tobytes());p.update(pred.tobytes());e.update(err.tobytes())
 row={'passed':True,'basis':b,'shots':B,'seed':seed,'inner_errors':bad,'circuit_sha256':g['circuit_sha256'],'syndrome_sha256':h.hexdigest(),'actual_sha256':o.hexdigest(),'predicted_sha256':p.hexdigest(),'residual_sha256':e.hexdigest(),'elapsed_ns':time.perf_counter_ns()-begin,'scope':'actual independent pinned circuit instances, one complete selected outer tile, no physical outer encoding executed'}
 (D/f'pilot-{b}.json').write_text(json.dumps(row,sort_keys=True));print(row,flush=True)
