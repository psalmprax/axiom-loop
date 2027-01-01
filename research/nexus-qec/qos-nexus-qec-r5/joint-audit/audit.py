"""Independent R5 joint integration replay: source generator, independent scheduling and stats."""
from pathlib import Path
import sys,json,hashlib,itertools,math
from fractions import Fraction as F
D=Path(__file__).parent;R=D.parent.parent
for p in (R/'qos-nexus-qec-r3/circuit/deps',D.parent/'geometry'):sys.path.insert(0,str(p))
import stim,pymatching,numpy as np
from scipy.stats import beta,binomtest
import toric
C=D.parent/'core/joint.json'
def sha(x):return hashlib.sha256(x).hexdigest()
def shas(x):return sha(str(x).encode())
def original(r):
 d=r['distance'];b=r['basis'];rounds=r['rounds']
 return (toric.circuit(d,b,0,rounds).without_noise() if r['geometry']=='periodic' else stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=rounds).flattened())
def migrate(ideal):
 # Identify X check ancillas independently from union of H supports.
 had={q.value for ins in ideal if ins.name=='H' for q in ins.targets_copy()}
 src=list(ideal);out=stim.Circuit()
 for i,ins in enumerate(src):
  op=ins.name;t=ins.targets_copy()
  if op=='H':assert i+1<len(src) and src[i+1].name=='TICK';continue
  if op=='TICK' and i and src[i-1].name=='H':continue
  if op not in ('R','MR'):out.append(ins);continue
  segment=[];prev=None
  for x in t:
   flag=x.value in had
   if prev is not None and flag!=prev:out.append(op+('X'if prev else ''),segment);segment=[]
   segment.append(x.value);prev=flag
  if segment:out.append(op+('X'if prev else ''),segment)
 return out
def noisy(ideal,p):
 counts={k:0 for k in ('gate_1q_locations','gate_2q_locations','idle_tick_locations','reset_locations','readout_locations','ticks')}
 coords=set(ideal.get_final_qubit_coordinates());acted=set();done=set();out=stim.Circuit()
 metadata={'QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS'}
 for ins in ideal:
  op=ins.name;t=ins.targets_copy()
  if op=='TICK':
   idle=sorted(coords.difference(acted,done));counts['idle_tick_locations']+=len(idle);counts['ticks']+=1
   if idle:out.append('DEPOLARIZE1',idle,p)
   out.append(ins);acted=set();continue
  if op in metadata:out.append(ins);continue
  qs=[q.value for q in t];assert all(q.is_qubit_target for q in t) and len(qs)==len(set(qs)) and acted.isdisjoint(qs);acted.update(qs)
  if op in ('R','RX'):
   out.append(ins);out.append('Z_ERROR'if op=='RX'else'X_ERROR',qs,p);counts['reset_locations']+=len(qs)
  elif op=='H':
   out.append(ins);out.append('DEPOLARIZE1',qs,p);counts['gate_1q_locations']+=len(qs)
  elif op=='CX':
   assert len(qs)%2==0;out.append(ins);out.append('DEPOLARIZE2',qs,p);counts['gate_2q_locations']+=len(qs)//2
  elif op in ('M','MX','MR','MRX'):
   error='Z_ERROR'if op.endswith('X')else'X_ERROR'
   out.append(error,qs,p);out.append(ins);counts['readout_locations']+=len(qs)
   if op.startswith('MR'):out.append(error,qs,p);counts['reset_locations']+=len(qs)
   else:done.update(qs)
  else:raise ValueError(op)
 assert out.without_noise()==ideal
 return out,counts
def stats(v,n):
 return {'fails':int(v),'shots':n,'rate':v/n,'lower95':float(beta.ppf(.025,v,n-v+1))if v else 0.,'upper95':float(beta.ppf(.975,v+1,n-v))if v<n else 1.}
def replay(c,r):
 # Reconstruct each byte digest from streamed fresh invocation of exact same seed,
 # chunk size and versions. Same-seed replay is reproducibility, not extra samples.
 seed=r['seed'];shots=r['ordinary']['block']['shots'];k=c.num_observables
 dem=c.detector_error_model(decompose_errors=True);assert shas(dem)==r['evidence']['dem_sha256']
 assert len(dem.shortest_graphlike_error())==r['graphlike_distance']
 sampler=c.compile_detector_sampler(seed=seed)
 dec=[pymatching.Matching.from_detector_error_model(dem),pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)]
 h=hashlib.sha256();pred=[hashlib.sha256(),hashlib.sha256()];lane=[[0]*k for _ in range(2)];block=[0,0];discord=[0,0];both=[0,0]
 for i in range(0,shots,4096):
  det,obs=sampler.sample(min(4096,shots-i),separate_observables=True,bit_packed=True);h.update(det.tobytes());h.update(obs.tobytes());errors=[]
  for j,m in enumerate(dec):
   y=m.decode_batch(det,bit_packed_shots=True,bit_packed_predictions=True,**({'enable_correlations':True}if j else {}))
   pred[j].update(y.tobytes())
   e=np.unpackbits(y^obs,bitorder='little',axis=1)[:,:k].astype(bool)
   lane[j]=[a+int(v)for a,v in zip(lane[j],e.sum(axis=0))];b=e.any(axis=1);block[j]+=int(b.sum());both[j]+=int(e.all(axis=1).sum());errors.append(b)
  discord[0]+=int(np.logical_and(errors[0],~errors[1]).sum());discord[1]+=int(np.logical_and(errors[1],~errors[0]).sum())
 assert h.hexdigest()==r['evidence']['sample_sha256'];assert [x.hexdigest()for x in pred]==r['evidence']['prediction_sha256']
 for j,key in enumerate(('ordinary','correlated')):
  assert stats(block[j],shots)==r[key]['block'] and [stats(v,shots)for v in lane[j]]==r[key]['lanes']
  if k==2:assert sum(lane[j])-block[j]==both[j]
 assert discord==[r['paired_disagreements']['correlated_only_correct'],r['paired_disagreements']['ordinary_only_correct']]
 p=float(binomtest(discord[0],sum(discord),.5).pvalue)if sum(discord)else 1.
 assert p==r['paired_disagreements']['exact_two_sided_p']
 return {'same_seed':seed,'shots_not_additive':shots,'stats_digest_passed':True,'sample_sha256':h.hexdigest(),'prediction_sha256':[x.hexdigest()for x in pred],'ordinary_block':block[0],'correlated_block':block[1],'lane_errors':lane,'both_lanes_failed':both if k==2 else None,'paired_disagreements':discord}
def main():
 j=json.loads(C.read_text());assert j['passed'] and len(j['rows'])==32
 out=[];seeds=set();selected={0,9,16,25,2,11,22,31}
 for i,r in enumerate(j['rows']):
  d=r['distance'];n=d*d;tor=r['geometry']=='periodic';k=2 if tor else 1
  data=n;anc=n if tor else n-1;checks_x=n//2 if tor else (n-1)//2
  assert r['modeled_qubits']==data+anc and r['logical_lanes']==k and r['qubits_per_lane']==(data+anc)/k
  # Structural operation counts independent of generator/noise implementation.
  rounds=r['rounds'];a=r['counts'];assert a['gate_1q_locations']==(0 if r['native_x']else 2*checks_x*rounds)
  assert a['gate_2q_locations']==4*d*(d if tor else d-1)*rounds
  assert a['reset_locations']==data+anc*(rounds+1) and a['readout_locations']==data+anc*rounds
  assert a['ticks']==rounds*(5 if r['native_x']else 7)
  src=original(r);ideal=migrate(src)if r['native_x']else src
  c,counts=noisy(ideal,float(r['p']));assert counts==a and shas(c)==r['evidence']['circuit_sha256']
  assert len(c.get_final_qubit_coordinates())==data+anc and c.num_observables==k
  assert r['seed'] not in seeds;seeds.add(r['seed'])
  for key in ('ordinary','correlated'):
   b=r[key]['block']['fails'];ls=[x['fails']for x in r[key]['lanes']]
   assert max(ls)<=b<=sum(ls)
  row={'index':i,'geometry':r['geometry'],'native_x':r['native_x'],'distance':d,'basis':r['basis'],'p':r['p'],'data':data,'ancillas':anc,'logical_lanes':k,'counts':counts,'circuit_sha256':shas(c),'same_seed_replay':replay(c,r)if i in selected else None}
  out.append(row);print(i,r['geometry'],d,r['basis'],r['native_x'],'replayed'if i in selected else 'structure',flush=True)
 result={'passed':True,'campaign_id':j['campaign_id'],'joint_receipt_sha256':sha(C.read_bytes()),'all_32_rederived_circuit_counts_and_hashes':True,'actual_same_seed_replays':len(selected),'rows':out,'footprint_pairs':[{'planar_d':5,'periodic_d':6,'planar_slots_per_lane':49,'periodic_slots_per_lane':36,'reduction':{'numerator':13,'denominator':49}},{'planar_d':7,'periodic_d':8,'planar_slots_per_lane':97,'periodic_slots_per_lane':64,'reduction':{'numerator':33,'denominator':97}}],'scope':'same explicit per-gate/idle tick/readout/reset categorical noise, independent reconstruction of physical schedules and exact seeded digests. Same-seed replay is not extra shots; cross-circuit seeds differ, decoder comparisons paired only within row. Two toric logical lanes share physical faults, block ANY rate measured directly, no independence assumed. Distances differ, comparisons are per-lane modeled slots, not equal distance or hardware mapping. Native RX/MRX assumption; no active live-state or 10M reliability guarantee.','versions':{'stim':stim.__version__,'pymatching':pymatching.__version__,'numpy':np.__version__},'source_hashes':{'toric.py':sha((D.parent/'geometry/toric.py').read_bytes()),'audit.py':sha(Path(__file__).read_bytes())}}
 (D/'receipt.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
