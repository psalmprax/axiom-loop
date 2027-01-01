"""R6 optimizer adapter: actual two-lane terminal memories with fixed native extraction."""
from pathlib import Path
import sys,json,hashlib,time
import numpy as np
P=Path(__file__).parent;R6=P.parent;ROOT=R6.parent
sys.path.insert(0,str(ROOT/'qos-nexus-qec-r5/core'))
import joint
from lattice import Geometry
import stim,pymatching
SCOPE='two logical lanes, 8 repeated categorical Pauli-noisy circuit rounds, native X reset/readout, separate X/Z terminal bases and p=.001/.005, ordinary periodic connectivity or two independent planar blocks; correlated PyMatching; empirical only'
SHOTS=16000

def cfg(w,h,s):return dict(kind='twisted_periodic',w=w,h=h,s=s,rounds=8,shots=SHOTS)
def baseline_config():return dict(kind='planar_pair',d=5,rounds=8,shots=SHOTS)
def generate(round_index,incumbent_config):
 if incumbent_config is None:return [baseline_config()]
 if incumbent_config['kind']=='planar_pair':
  d=incumbent_config['d'];a=[cfg(d*d+1,1,d)if d%2 else cfg(d,d,0)]
  if d==5:a+= [cfg(6,5,1),cfg(6,6,0)]
  return a[:2] if round_index==0 else a[2:] if round_index==1 else []
 d=min(Geometry(*(incumbent_config[k]for k in ('w','h','s'))).distance)
 if d==6:opts=[cfg(6,6,2),cfg(18,2,6),cfg(6,6,4),cfg(18,2,12)]
 elif d==8:opts=[cfg(8,8,2),cfg(8,8,4),cfg(16,4,8),cfg(32,2,8)]
 elif d%2:opts=[cfg(d*d+1,1,d),cfg(d*d+1,1,d*d+1-d)]
 else:opts=[cfg(d,d,0)]
 return [x for x in opts if x!=incumbent_config][2*max(0,round_index):2*max(0,round_index)+2]
def shabytes(x):return hashlib.sha256(x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def _run(config,seed):
 if set(config) not in ({'kind','w','h','s','rounds','shots'},{'kind','d','rounds','shots'}):raise ValueError('schema')
 if config['rounds']!=8 or config['shots']<=0:raise ValueError('fixed rounds and positive sample')
 n=config['shots'];g=None
 if config['kind']=='twisted_periodic':
  g=Geometry(config['w'],config['h'],config['s']);cert=g.certificate();distance=min(g.distance);lanes=2;blocks=1
 elif config['kind']=='planar_pair':
  distance=config['d'];lanes=1;blocks=2;cert=dict(distance=[distance,distance],logical_lanes=2,physical_per_lane=2*distance**2-1)
 else:raise ValueError('unknown geometry')
 result=[];resources=None
 for i,b in enumerate('xz'):
  for j,pp in enumerate((.001,.005)):
   # identical scheduler and cycle count, seed derivation fixed independently of config
   src=g.circuit(b,8)if g else joint.optimize(stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=distance,rounds=8).flattened())
   ideal=src.compile_detector_sampler(seed=111);ds0,o0=ideal.sample(32,separate_observables=True);assert not np.any(ds0)and not np.any(o0)
   joint.schedule.P=pp;c,counts=joint.schedule.noisy(src);dem=c.detector_error_model(decompose_errors=True);dist=len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False));assert dist>=distance
   mat=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True);fails=[];digest=[]
   for k in range(blocks):
    z=(int(seed)+i*1009+j*2003+k*4001)%(2**63-1);syn,obs=c.compile_detector_sampler(seed=z).sample(n,separate_observables=True,bit_packed=True);pr=mat.decode_batch(syn,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True);err=np.unpackbits(obs^pr,axis=1,bitorder='little')[:,:lanes];fails.append(err);digest.append(dict(seed=z,syndrome_sha256=shabytes(syn.tobytes()),observation_sha256=shabytes(obs.tobytes()),prediction_sha256=shabytes(pr.tobytes())))
   error=np.concatenate(fails,axis=1);assert error.shape==(n,2);f=int(error.any(axis=1).sum());lf=error.sum(axis=0).tolist();phy=blocks*len(c.get_final_qubit_coordinates());res=dict(physical_qubits=phy,physical_per_logical=phy//2,logical_lanes=2,rounds=8,gate_1q_locations=counts['gate_1q_locations']*blocks,gate_2q_locations=counts['gate_2q_locations']*blocks,idle_tick_locations=counts['idle_tick_locations']*blocks,readout_locations=counts['readout_locations']*blocks,reset_locations=counts['reset_locations']*blocks,ticks=counts['ticks'])
   if resources is None:resources=res
   else:assert resources==res
   result.append(dict(basis=b,p=str(pp),fails=f,shots=n,lane_fails=lf,circuit_graphlike_distance=dist,circuit_sha256=joint.sha(c),dem_sha256=joint.sha(dem),transcripts=digest))
 # same block-of-two metric for both topologies; risk on fixed mixture, separate strata exposed
 return dict(config=config,seed=seed,scope=SCOPE,empirical_error=dict(fails=sum(r['fails']for r in result),shots=sum(r['shots']for r in result)),strata={r['basis']+'_p'+('001'if r['p']=='0.001'else'005'):dict(fails=r['fails'],shots=r['shots'])for r in result},resources=resources,distance=distance,rows=result,geometry_certificate=cert,source_pins={x:shabytes((ROOT/x).read_bytes())for x in ['qos-nexus-qec-r5/core/joint.py','qos-nexus-qec-r5/extraction/schedule.py']},local_hashes={x:shabytes((P/x).read_bytes())for x in ['lattice.py','adapter.py']})
def evaluate(config,seed,output_dir):
 d=Path(output_dir);d.mkdir(parents=True,exist_ok=True);a=_run(config,seed);f=d/'geometry-evidence.json';f.write_bytes(canonical(a)+b'\n');return {**a,'artifacts':{f.name:shabytes(f.read_bytes())}}
def verify(config,seed,result,output_dir):
 try:
  a=_run(config,seed);f=Path(output_dir)/'geometry-evidence.json';assert f.read_bytes()==canonical(a)+b'\n';return result=={**a,'artifacts':{f.name:shabytes(f.read_bytes())}}
 except (ValueError,AssertionError,RuntimeError,OSError):return False

def source_paths():
 return [P/'adapter.py',P/'lattice.py',ROOT/'qos-nexus-qec-r5/core/joint.py',ROOT/'qos-nexus-qec-r5/extraction/schedule.py',ROOT/'qos-nexus-qec-r5/geometry/toric.py',ROOT/'qos-nexus-qec-r4/circuit/pair_projection.py',ROOT/'qos-nexus-qec-r2/circuit/projected_bound.py',ROOT/'qos-nexus-qec-r2/circuit/projected_decoder.py', *native_sources()]

def native_sources():
 # Bind the actual installed packages, even outside the original restore directory.
 result=[]
 for module in (stim,pymatching):
  base=Path(module.__file__).resolve().parent
  result.extend(sorted(base.glob('*.so')))
  result.append(base/'__init__.py')
 result.append(Path(pymatching.__file__).resolve().parent/'matching.py')
 return result
