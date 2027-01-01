"""Combine periodic geometry, native X extraction and correlated matching.
All geometries go through one explicit gate/reset/readout/idle noise scheduler
(R4 contract), not incomparable generator defaults. Terminal basis only.
"""
from pathlib import Path
import hashlib,itertools,json,sys,time
D=Path(__file__).resolve().parents[1];ROOT=D.parent
for p in (ROOT/'qos-nexus-qec-r3/circuit/deps',ROOT/'qos-nexus-qec-r2/circuit',ROOT/'qos-nexus-qec-r4/circuit',D/'extraction',D/'geometry'):sys.path.insert(0,str(p))
import stim,pymatching,numpy as np
from scipy.stats import beta,binomtest
import schedule,toric

def sha(x):return hashlib.sha256(str(x).encode()).hexdigest()
def optimize(src):
 xs={t.value for a in src if a.name=='H' for t in a.targets_copy()};out=stim.Circuit();skip=False
 for a in src:
  if skip:
   assert a.name=='TICK';skip=False;continue
  if a.name=='H':
   assert set(t.value for t in a.targets_copy())==xs;skip=True;continue
  if a.name in ('R','MR'):
   for isx,ts in itertools.groupby(a.targets_copy(),lambda t:t.value in xs):out.append(a.name+('X' if isx else ''),[t.value for t in ts])
  else:out.append(a)
 assert not skip;return out

def stats(f,n):
 f=int(f);return {'fails':f,'shots':n,'rate':f/n,'lower95':float(beta.ppf(.025,f,n-f+1))if f else 0.,'upper95':float(beta.ppf(.975,f+1,n-f))if f<n else 1.}
def experiment(d,b,p,kind,direct,rounds,shots,seed):
 start=time.monotonic();src=(toric.circuit(d,b,0,rounds).without_noise() if kind=='periodic' else stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=rounds).flattened())
 ideal=optimize(src) if direct else src
 assert src.num_measurements==ideal.num_measurements and src.num_detectors==ideal.num_detectors and src.num_observables==ideal.num_observables
 assert [str(i)for i in src if i.name in ('DETECTOR','OBSERVABLE_INCLUDE')]==[str(i)for i in ideal if i.name in ('DETECTOR','OBSERVABLE_INCLUDE')]
 det,obs=ideal.compile_detector_sampler(seed=seed).sample(128,separate_observables=True);assert not np.any(det) and not np.any(obs)
 schedule.P=p;c,counts=schedule.noisy(ideal);dem=c.detector_error_model(decompose_errors=True);dist=len(dem.shortest_graphlike_error());assert dist>=d
 plain=pymatching.Matching.from_detector_error_model(dem);corr=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
 sample=c.compile_detector_sampler(seed=seed);f=np.zeros((2,c.num_observables),np.int64);block=[0,0];discord=[0,0];h=hashlib.sha256();predhash=[hashlib.sha256(),hashlib.sha256()]
 for i in range(0,shots,4096):
  det,obs=sample.sample(min(4096,shots-i),separate_observables=True,bit_packed=True);h.update(det.tobytes());h.update(obs.tobytes())
  preds=[plain.decode_batch(det,bit_packed_shots=True,bit_packed_predictions=True),corr.decode_batch(det,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)];fails=[]
  for k,pr in enumerate(preds):
   predhash[k].update(pr.tobytes());err=np.unpackbits(pr^obs,axis=1,bitorder='little')[:,:c.num_observables].astype(bool);f[k]+=err.sum(axis=0);z=err.any(axis=1);block[k]+=int(z.sum());fails.append(z)
  discord[0]+=int((fails[0]&~fails[1]).sum());discord[1]+=int((fails[1]&~fails[0]).sum())
 active=len(c.get_final_qubit_coordinates());res={'distance':d,'basis':b,'p':str(p),'geometry':kind,'native_x':direct,'rounds':rounds,'logical_lanes':c.num_observables,'modeled_qubits':active,'qubits_per_lane':active/c.num_observables,'counts':counts,'noiseless_checks':128,'graphlike_distance':dist,'evidence':{'circuit_sha256':sha(c),'dem_sha256':sha(dem),'sample_sha256':h.hexdigest(),'prediction_sha256':[v.hexdigest()for v in predhash]},'ordinary':{'block':stats(block[0],shots),'lanes':[stats(v,shots)for v in f[0]]},'correlated':{'block':stats(block[1],shots),'lanes':[stats(v,shots)for v in f[1]]},'paired_disagreements':{'correlated_only_correct':discord[0],'ordinary_only_correct':discord[1],'exact_two_sided_p':float(binomtest(discord[0],sum(discord),.5).pvalue)if sum(discord)else 1.},'seed':seed,'runtime_s':time.monotonic()-start}
 print(d,b,p,kind,direct,block,discord,flush=True);return res

def main():
 # Comparable equal/near footprint options: 5 planar 49 physical per lane vs
 # 6 periodic 36; 7 planar 97 vs 8 periodic 64. Both consume 7 rounds.
 out=D/'core/joint.json';rows=[];shots=100000
 for d,kind in [(5,'planar'),(6,'periodic'),(7,'planar'),(8,'periodic')]:
  for b in 'xz':
   for p in (.001,.005):
    for native in (False,True):
     seed=441121+d*100+(b=='z')*40+int(p*1000)*3+native
     rows.append(experiment(d,b,p,kind,native,rounds=8,shots=shots,seed=seed));out.write_text(json.dumps({'campaign_id':json.loads((D/'campaign.json').read_text())['problem_id'],'passed':len(rows)==32,'scope':'fresh basis terminal circuit simulation, exact independent categorical physical locations; correlated decoder handles within-location outcomes; native RX/MRX assumption; no hardware target claim','rows':rows},indent=2)+'\n')
if __name__=='__main__':main()
