"""R6 exact posterior kernel adapter. No logical labels influence predictions."""
from pathlib import Path
import sys,json,time,re,hashlib,subprocess
HOME=Path(__file__).resolve().parent
WORK=HOME.parents[1]
sys.path[:0]=[str(WORK/p) for p in ('qos-nexus-qec-r5/decoder-cache','qos-nexus-qec-r5/gate','qos-nexus-qec-r5/extraction','qos-nexus-qec-r4/circuit','qos-nexus-qec-r2/circuit')]
import cache_study as c5
from bell import build as bell_build,noisy as bell_noise
import numpy as np
import stim,pymatching
SCOPE='R6 frozen d5 stress Z memory + d3 native-Bell X/Z; 40000 shots each; categorical truncated order3, correlated fallback; equal exact mass outputs'
SHOT=40000
BASE=WORK/'qos-nexus-qec-r5/decoder-cache'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def canon(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def source_paths():
    return [HOME/'adapter.py',HOME/'sparse_fused.cpp',BASE/'fast_order3.cpp',BASE/'cache_study.py',BASE/'receipt.json',WORK/'qos-nexus-qec-r5/decoder/study.py',WORK/'qos-nexus-qec-r5/decoder/receipt.json',WORK/'qos-nexus-qec-r5/gate/bell.py',WORK/'qos-nexus-qec-r5/extraction/schedule.py',WORK/'qos-nexus-qec-r4/circuit/pair_projection.py',WORK/'qos-nexus-qec-r2/circuit/projected_bound.py',WORK/'qos-nexus-qec-r2/circuit/projected_decoder.py',WORK/'qos-nexus-qec/circuit/circuit_noise.py',WORK/'qos-nexus-qec/circuit/fault_census.py']
def baseline_config():return {'variant':'r5_sparse'}
def generate(round_index,incumbent_config):
    return [{'variant':'r6_fused'}] if incumbent_config==baseline_config() or incumbent_config is None else []
def exe(config):
    v=config.get('variant')
    if v=='r5_sparse':return compile_source(BASE/'fast_order3.cpp',HOME/'r5_sparse')
    if v=='r6_fused':return compile_source(HOME/'sparse_fused.cpp',HOME/'sparse_fused')
    raise ValueError('unknown variant')
def compile_source(source,target):
    # Source-bound executable generation even on fresh machine; atomic replacement.
    import os,tempfile
    pin=target.with_suffix('.sha256')
    d=sha(source)
    if not (target.exists() and pin.exists() and pin.read_text()==d+' '+sha(target)):
        fd,tmp=tempfile.mkstemp(prefix=target.name+'.',dir=HOME);os.close(fd)
        try:
            subprocess.run(['g++','-O3','-std=c++17',str(source),'-o',tmp],check=True)
            os.replace(tmp,target);pin.write_text(d+' '+sha(target))
        finally:
            Path(tmp).unlink(missing_ok=True)
    return target
def panel_data(seed):
    for i,(name,c) in enumerate([('d5_stress_z',c5.stress_circuit('z',5)),('bell_x',bell_noise(bell_build(3,'x',True))[0]),('bell_z',bell_noise(bell_build(3,'z',True))[0])]):
        s=seed+100*i
        ds,obs=c.compile_detector_sampler(seed=s).sample(SHOT,separate_observables=True,bit_packed=True)
        yield name,c,s,ds,obs[:,0]
def products(loc,N,variant):
    ss=set().union(*(set(f) for f in loc))
    counts=[len(ss)]+[sum((k>>j)&1 for k in ss) for j in range(N+1)]
    return sum(k*k for k in counts) if variant=='r5_sparse' else sum(k*(k+1)//2 for k in counts)
def compute(config,seed):
    op=exe(config);out=[]
    for name,c,s,ds,obs in panel_data(seed):
        start=time.perf_counter_ns();loc,_,info=c5.catalogue(c,s+1);q,inv=c5.rows(ds);prep=time.perf_counter_ns()-start
        dem=c.detector_error_model(decompose_errors=True);m=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
        t=time.perf_counter_ns();corr=m.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0];corr_ns=time.perf_counter_ns()-t
        t=time.perf_counter_ns();a,stats=c5.call(op,c.num_detectors,loc,q);kernel=time.perf_counter_ns()-t
        t=time.perf_counter_ns();p2,p3=c5.classify(a,inv,corr);cls=time.perf_counter_ns()-t
        counts={k:int(v) for k,v in re.findall(r'([A-Za-z0-9_]+) (\d+)',stats)}
        out.append(dict(name=name,seed=s,shots=len(ds),detectors=c.num_detectors,unique_syndromes=len(q),circuit_sha256=c5.strsha(c),catalogue_sha256=c5.digest([sorted(f.items()) for f in loc]),syndromes_sha256=sha_bytes(ds.tobytes()),observables_sha256=sha_bytes(obs.tobytes()),mass_sha256=sha_bytes(canon(a)),prediction_sha256=sha_bytes(p3.tobytes()),errors={'correlated':int((corr!=obs).sum()),'order2':int((p2!=obs).sum()),'order3':int((p3!=obs).sum())},resources={'sparse_probes':counts['sparse_probe_lookups'],'pair_products':products(loc,c.num_detectors,config['variant'])},timing_ns={'prepare':prep,'kernel':kernel,'correlated':corr_ns,'classify':cls,'inclusive':prep+kernel+corr_ns+cls},catalogue=info,stats=stats))
    return out
def metrics(rows):
    return dict(empirical_error={'fails':sum(x['errors']['order3'] for x in rows),'shots':sum(x['shots'] for x in rows)},resources={k:sum(x['resources'][k] for x in rows) for k in ('sparse_probes','pair_products')})
def evaluate(config,seed,output_dir):
    output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    rows=compute(config,seed)
    obj={'schema':'qos.r6.decoder.v1','scope':SCOPE,'config':config,'seed':seed,'source_pins':{str(p.relative_to(WORK)):sha(p) for p in source_paths()},'rows':rows}
    p=output_dir/'decoder.json';p.write_bytes(canon(obj)+b'\n')
    return {'scope':SCOPE,**metrics(rows),'artifacts':{'decoder.json':sha(p)}}
def strip_timing(rows):
    return [{k:v for k,v in x.items() if k!='timing_ns'} for x in rows]
def verify(config,seed,result,output_dir):
    try:
        p=Path(output_dir)/'decoder.json'
        if sha(p)!=result['artifacts']['decoder.json'] or result['scope']!=SCOPE:return False
        obj=json.loads(p.read_bytes())
        if obj['config']!=config or obj['seed']!=seed or obj['scope']!=SCOPE or obj['source_pins']!={str(p.relative_to(WORK)):sha(p) for p in source_paths()}:return False
        if metrics(obj['rows'])!={k:result[k] for k in ('empirical_error','resources')}:return False
        actual=compute(config,seed)
        if strip_timing(actual)!=strip_timing(obj['rows']):return False
        if config!=baseline_config():
            # Replay sealed R5 sparse mass computation without trusting the candidate.
            old=compute(baseline_config(),seed)
            if any(any(a[k]!=b[k] for k in ('mass_sha256','prediction_sha256','errors','syndromes_sha256','observables_sha256','catalogue_sha256','circuit_sha256')) for a,b in zip(actual,old)):return False
        return True
    except Exception:return False
def decode_circuit(c,ds,seed=202701030701):
    if not isinstance(c,stim.Circuit) or not 1<=c.num_detectors<=126 or c.num_observables!=1:raise ValueError('unsupported detector ABI')
    c=c.flattened()
    allowed={'QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS','TICK','R','RX','H','CX','M','MX','MR','MRX','X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'}
    if any(i.name not in allowed for i in c):raise ValueError('unsupported circuit gate/noise')
    if not isinstance(ds,np.ndarray) or ds.dtype!=np.uint8 or ds.ndim!=2 or ds.shape[1]!=(c.num_detectors+7)//8 or not len(ds):raise ValueError('expected packed uint8 syndrome rows')
    loc,_,_=c5.catalogue(c,seed);q,inv=c5.rows(ds);op=exe({'variant':'r6_fused'})
    a,stats=c5.call(op,c.num_detectors,loc,q)
    corr=pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=True),enable_correlations=True).decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0]
    p2,p3=c5.classify(a,inv,corr)
    return {'correlated':corr,'order2':p2,'order3':p3,'stats':stats}
if __name__=='__main__':
    for s in (202701030701,202701030702):
        for v in ('r5_sparse','r6_fused'):
            p=HOME/'results'/str(s)/v
            r=evaluate({'variant':v},s,p)
            print(s,v,r,flush=True)
