"""Matched repeated noisy extraction evaluation, no extreme-tail extrapolation."""
from pathlib import Path
import hashlib,json,time,math,random
import stim,pymatching,numpy as np
from toric import circuit,check_geometry
P=Path(__file__).parent

def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def baseline(d,b,p,r):return stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=r,after_clifford_depolarization=p,before_round_data_depolarization=p,before_measure_flip_probability=p,after_reset_flip_probability=p)
def stats(e,n):
 p=e/n;z=1.959963984540054;den=1+z*z/n;c=(p+z*z/(2*n))/den;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
 return {'failures':int(e),'trials':int(n),'rate':format(p,'.12g'),'wilson95':[format(max(0,c-h),'.12g'),format(min(1,c+h),'.12g')]}
def count(c):
 r={}
 for ins in c.flattened():
  k=ins.name;t=ins.targets_copy();n=len(t)
  if k in ('CX','DEPOLARIZE2'):n//=2
  if k not in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS','TICK'):r[k]=r.get(k,0)+n
 return r

def run():
 data=[];geo=[]
 for d in (4,6,8,10):geo.append({'d':d,**check_geometry(d)})
 shots=128000
 for d in (4,6,8):
  for p in (.001,.005):
   for b in 'xz':
    for kind in ('rotated_planar','rotated_periodic'):
     start=time.monotonic();c=(baseline(d,b,p,d)if kind=='rotated_planar'else circuit(d,b,p,d));ideal=c.without_noise();de=ideal.compile_detector_sampler(seed=37243).sample(128,separate_observables=True);assert not np.any(de[0]) and not np.any(de[1])
     dem=c.detector_error_model(decompose_errors=True);dist=len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False));assert dist==d
     mat=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
     seed=631915+d*100+round(p*1000)*10+(b=='z')*2+(kind=='rotated_periodic');sy,obs=c.compile_detector_sampler(seed=seed).sample(shots,separate_observables=True,bit_packed=True)
     pred=mat.decode_batch(sy,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True);err=np.unpackbits(obs^pred,axis=1,bitorder='little')[:,:c.num_observables];fail=err.any(axis=1)
     # actual correlated PyMatching result; union for two logicals plus per-lane marginals; no IID assumption between lanes
     nphy=len(c.get_final_qubit_coordinates());assert nphy==2*d*d-(kind=='rotated_planar');r=dict(d=d,basis=b,p=str(p),rounds=d,kind=kind,logical_lanes=c.num_observables,physical=nphy,physical_per_lane=nphy//c.num_observables,detectors=c.num_detectors,graphlike_circuit_distance=dist,shots=shots,block=stats(fail.sum(),shots),lanes=[stats(err[:,i].sum(),shots)for i in range(c.num_observables)],noiseless_shots=128,noise_and_gate_counts=count(c),circuit_sha256=sha(str(c)),dem_sha256=sha(str(dem)),seed=seed,syndrome_sha256=hashlib.sha256(sy.tobytes()).hexdigest(),actual_observation_sha256=hashlib.sha256(obs.tobytes()).hexdigest(),prediction_sha256=hashlib.sha256(pred.tobytes()).hexdigest(),seconds=round(time.monotonic()-start,6));data.append(r);print(d,p,b,kind,r['block'],flush=True)
     (P/'runs.json').write_text(json.dumps(dict(passed=True,scope='Actual noisy gate/reset/readout and repeated extraction with independent identical circuit-level depolarizing model, correlated PyMatching, matching rounds and distance. Empirical Wilson intervals per marginal or block only, no 1e-23 tail claim.',versions=dict(stim=stim.__version__,pymatching=pymatching.__version__,numpy=np.__version__),geometry=geo,runs=data),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
