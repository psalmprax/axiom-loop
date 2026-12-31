"""Fresh cross-distance equal-or-less physical footprint comparison, fixed 13 rounds."""
from run import P,baseline,circuit,stats,count,sha
import json,hashlib,time
import stim,pymatching,numpy as np

def run():
 data=[];shots=96000
 for da,db in [(5,6),(6,8),(8,10)]:
  for p in (.001,.005):
   for b in 'xz':
    for kind,d in [('rotated_planar',da),('rotated_periodic',db)]:
     start=time.monotonic();c=(baseline(d,b,p,13)if kind=='rotated_planar'else circuit(d,b,p,13));dem=c.detector_error_model(decompose_errors=True);dist=len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False));assert dist==d
     mat=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True);seed=17001+d*108+round(p*1000)*10+(b=='z')*2+(kind=='rotated_periodic');sy,obs=c.compile_detector_sampler(seed=seed).sample(shots,separate_observables=True,bit_packed=True);pred=mat.decode_batch(sy,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True);err=np.unpackbits(obs^pred,axis=1,bitorder='little')[:,:c.num_observables];fail=err.any(axis=1)
     r=dict(pair=[da,db],d=d,basis=b,p=str(p),rounds=13,kind=kind,logical_lanes=c.num_observables,physical=len(c.get_final_qubit_coordinates()),physical_per_lane=len(c.get_final_qubit_coordinates())//c.num_observables,detectors=c.num_detectors,graphlike_circuit_distance=dist,shots=shots,block=stats(fail.sum(),shots),lanes=[stats(err[:,i].sum(),shots)for i in range(c.num_observables)],noise_and_gate_counts=count(c),circuit_sha256=sha(str(c)),dem_sha256=sha(str(dem)),seed=seed,syndrome_sha256=hashlib.sha256(sy.tobytes()).hexdigest(),actual_observation_sha256=hashlib.sha256(obs.tobytes()).hexdigest(),prediction_sha256=hashlib.sha256(pred.tobytes()).hexdigest(),seconds=round(time.monotonic()-start,6));data.append(r);print(da,db,p,b,kind,r['block']['failures'],[x['failures']for x in r['lanes']],flush=True)
     (P/'footprint.json').write_text(json.dumps(dict(passed=True,scope='Fresh same 13 extraction rounds, lower physical footprint periodic and higher distance; same physical channel. No rare-error extrapolation.',runs=data),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
