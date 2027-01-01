"""Small two-lane joint logical posterior; strict exact categorical circuit scope."""
from pathlib import Path
import sys,os,random,subprocess,re,json,time,itertools,hashlib
from collections import defaultdict,Counter
HOME=Path(__file__).resolve().parent
WORK=HOME.parents[1]
os.environ.setdefault('MPLCONFIGDIR','/tmp/mpl-r6-joint')
sys.path[:0]=[str(WORK/p) for p in ('qos-nexus-qec-r5/decoder-cache','qos-nexus-qec-r5/core','qos-nexus-qec-r6/geometry','qos-nexus-qec-r6/decoder')]
# import R5 module explicitly before other paths may shadow it
import cache_study as c5
import joint as geom
from lattice import Geometry
import numpy as np
import stim,pymatching
from scipy.stats import binomtest
SCOPE='d3 two-logical-lane memories, 8 repeated native-X circuit rounds, categorical physical p=.001/.005, separate terminal X/Z bases; joint block failures; finite simulation'
SHOT=25000
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def h(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def source_paths():
    return [HOME/'adapter.py',HOME/'joint_posterior.cpp',WORK/'qos-nexus-qec-r6/geometry/lattice.py',WORK/'qos-nexus-qec-r5/core/joint.py',WORK/'qos-nexus-qec-r5/extraction/schedule.py',WORK/'qos-nexus-qec-r5/decoder/study.py',WORK/'qos-nexus-qec/circuit/fault_census.py']
def baseline_config():return {'geometry':'planar_pair','decoder':'correlated'}
def generate(round_index,incumbent_config):
    if round_index==0:return [dict(geometry=g,decoder=d) for g,d in [('planar_pair','joint_order3'),('twisted','correlated'),('twisted','joint_order3')] if dict(geometry=g,decoder=d)!=incumbent_config]
    return []
def signature(terms,N,M):
    out=0
    for t in terms:
        if t.is_relative_detector_id():
            if not 0<=t.val<N:raise ValueError('bad detector')
            out^=1<<t.val
        elif t.is_logical_observable_id():
            if not 0<=t.val<M:raise ValueError('bad observable')
            out^=1<<(N+t.val)
        else:raise ValueError('unsupported signature')
    return out
def catalogue(c,p,seed):
    N=c.num_detectors;M=c.num_observables
    if not 1<=M<=2 or N<1 or N+M>127:raise ValueError('joint native signature ABI unsupported')
    if p not in (.001,.005):raise ValueError('unsupported noise')
    D=15*(round(1/p)-1);explain={}
    allowed={'QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS','TICK','R','RX','H','CX','M','MX','MR','MRX','X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'}
    for e in c.explain_detector_error_model_errors():
        sig=signature([t.dem_target for t in e.dem_error_terms],N,M)
        for q in e.circuit_error_locations:
            assert len(q.stack_frames)==1 and q.flipped_measurement is None
            k=(q.stack_frames[0].instruction_offset,q.instruction_targets.target_range_start,c5.paulis([t.gate_target for t in q.flipped_pauli_product]))
            assert k not in explain or explain[k]==sig
            explain[k]=sig
    loc=[];raw=[];seen=set()
    for i,inst in enumerate(c):
        op=inst.name
        if op not in allowed:raise ValueError('unsupported gate/noise')
        if op not in ('X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'):continue
        if abs(inst.gate_args_copy()[0]-p)>1e-14:raise ValueError('nonuniform p unsupported')
        qubits=[t.value for t in inst.targets_copy()]
        stride=2 if op=='DEPOLARIZE2' else 1
        if stride==2:opts=[x for x in itertools.product('IXYZ',repeat=2) if x!=('I','I')]
        elif op=='DEPOLARIZE1':opts=[(x,) for x in 'XYZ']
        else:opts=[(op[0],)]
        weight=15//len(opts)
        for j in range(0,len(qubits),stride):
            f=defaultdict(int)
            for alt in opts:
                targets=[c5.P_GATE[v](q) for v,q in zip(alt,qubits[j:j+stride]) if v!='I']
                k=(i,j,c5.paulis(targets));seen.add(k)
                sig=explain.get(k,0);f[sig]+=weight;raw.append((i,targets,sig))
            loc.append(dict(f))
    assert set(explain)<=seen
    # Fixed independent injected controls test both logical coordinates, including
    # each observed logical mask when present, no label from Monte Carlo used.
    rng=random.Random(seed);control=rng.sample(raw,min(64,len(raw)))
    for l in range(1<<M):
        r=next((x for x in raw if x[2]>>N==l),None)
        if r and r not in control:control.append(r)
    for i,targets,sig in control:
        inj=c[:i].without_noise();inj.append('E',targets,1);inj+=c[i+1:].without_noise()
        ds,obs=inj.compile_detector_sampler(seed=seed).sample(2,separate_observables=True,bit_packed=True)
        assert np.all(ds==ds[0]) and np.all(obs==obs[0])
        assert int.from_bytes(ds[0].tobytes(),'little')|(int(obs[0,0])<<N)==sig
    return loc,D,{'locations':len(loc),'alternatives':len(raw),'injected':len(control),'distinct_signatures':len(set().union(*(set(f) for f in loc))),'catalogue_sha256':h(canon([sorted(f.items()) for f in loc]))}
def exe():
    # Build atomic immutable-source-bound binary; no reliance on a stale executable.
    import tempfile
    p=HOME/'joint_posterior';s=HOME/'joint_posterior.cpp';m=HOME/'binary.sha'
    if not(p.exists() and m.exists() and m.read_text()==sha(s)+' '+sha(p)):
        fd,tmp=tempfile.mkstemp(prefix='build-',dir=HOME);os.close(fd)
        try:
            subprocess.run(['g++','-O3','-std=c++17',str(s),'-o',tmp],check=True)
            os.replace(tmp,p);m.write_text(sha(s)+' '+sha(p))
        finally:Path(tmp).unlink(missing_ok=True)
    return p
def mass(N,M,D,loc,q):
    lines=[f'{N} {len(loc)} {len(q)} {D} {M}']
    for f in loc:lines.append(str(len(f)));lines.extend(f'{c5.keystr(k)} {v}' for k,v in sorted(f.items()))
    lines.extend(c5.keystr(k) for k in q)
    out=subprocess.run([str(exe())],input='\n'.join(lines)+'\n',text=True,capture_output=True,check=True)
    rows=[tuple(map(int,x.split())) for x in out.stdout.splitlines()]
    assert len(rows)==len(q) and all(len(r)==2*(1<<M) and min(r)>=0 for r in rows)
    return rows,out.stderr.strip()
def classify(rows,inv,corr,M,o):
    K=1<<M;j=(o-2)*K
    opts=[r[j:j+K] for r in rows]
    valid=np.array([max(r)>0 for r in opts]);pred=np.array([max(range(K),key=lambda l:r[l]) for r in opts],dtype=np.uint8)
    return np.where(valid[inv],pred[inv],corr)
def decode(c,p,ds,seed):
    t=time.perf_counter_ns();dem=c.detector_error_model(decompose_errors=True)
    mat=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    corr=mat.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0]
    corr_ns=time.perf_counter_ns()-t
    t=time.perf_counter_ns();loc,D,info=catalogue(c,p,seed);q,inv=c5.rows(ds);prep=time.perf_counter_ns()-t
    if info['distinct_signatures']>2000:raise ValueError('native signature count unsupported')
    t=time.perf_counter_ns();a,stats=mass(c.num_detectors,c.num_observables,D,loc,q);kernel=time.perf_counter_ns()-t
    t=time.perf_counter_ns();p2=classify(a,inv,corr,c.num_observables,2);p3=classify(a,inv,corr,c.num_observables,3);cls=time.perf_counter_ns()-t
    return {'correlated':corr,'order2':p2,'joint_order3':p3},dict(catalogue=info,mass_sha256=h(canon(a)),unique_syndromes=len(q),stats=stats,timings_ns={'correlated':corr_ns,'prepare':prep,'kernel':kernel,'classify':cls})
def run(geometry,seed):
    rows=[];resources=None
    for i,b in enumerate('xz'):
      for j,p in enumerate((.001,.005)):
        g=Geometry(10,1,3) if geometry=='twisted' else None
        src=g.circuit(b,8) if g else geom.optimize(stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=3,rounds=8).flattened())
        z0,o0=src.compile_detector_sampler(seed=123).sample(32,separate_observables=True);assert not np.any(z0) and not np.any(o0)
        geom.schedule.P=p;c,cnts=geom.schedule.noisy(src)
        dist=len(c.detector_error_model(decompose_errors=True).shortest_graphlike_error(ignore_ungraphlike_errors=False));assert dist>=3
        blocks=1 if g else 2
        pred={k:np.zeros(SHOT,dtype=np.uint8) for k in ('correlated','order2','joint_order3')};obs=np.zeros(SHOT,dtype=np.uint8);trans=[]
        for k in range(blocks):
          s=seed+100*i+1000*j+10000*k
          ds,o=c.compile_detector_sampler(seed=s).sample(SHOT,separate_observables=True,bit_packed=True)
          pp,info=decode(c,p,ds,s+1)
          for n,v in pp.items():pred[n]|=v<<k
          obs|=o[:,0]<<k
          trans.append(dict(seed=s,syndromes_sha256=h(ds.tobytes()),observables_sha256=h(o.tobytes()),**info))
        errors={n:int(np.count_nonzero(v^obs)) for n,v in pred.items()}
        paired={}
        for n in ('correlated','order2'):
            a=(pred[n]!=obs);z=(pred['joint_order3']!=obs)
            paired[n]={'baseline_only':int((a&~z).sum()),'candidate_only':int((~a&z).sum())}
        rr={k:v*blocks for k,v in cnts.items() if k!='ticks'};rr.update(physical_qubits=len(c.get_final_qubit_coordinates())*blocks,ticks=cnts['ticks'],logical_lanes=2)
        if resources is None:resources=rr
        else:assert resources==rr
        rows.append(dict(basis=b,p=str(p),shots=SHOT,errors=errors,paired=paired,prediction_sha256={k:h(v.tobytes()) for k,v in pred.items()},circuit_sha256=c5.strsha(c),graphlike_distance=dist,detectors_per_block=c.num_detectors,logical_per_block=c.num_observables,transcripts=trans))
    return rows,resources
def evaluate(config,seed,output_dir):
    if config.get('geometry') not in ('planar_pair','twisted') or config.get('decoder') not in ('correlated','joint_order3'):raise ValueError('bad config')
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    rows,res=run(config['geometry'],seed)
    data={'scope':SCOPE,'config':config,'seed':seed,'rows':rows,'resources':res,'source_pins':{str(p.relative_to(WORK)):sha(p) for p in source_paths()}}
    p=out/'joint.json';p.write_bytes(canon(data)+b'\n')
    return result(config,rows,res,p)
def result(config,rows,res,p):
    res={**res,'posterior_sparse_probes':sum(int(re.search(r'sparse_probe_lookups (\d+)',t['stats']).group(1)) for x in rows for t in x['transcripts']) if config['decoder']=='joint_order3' else 0,'posterior_unique_syndromes':sum(t['unique_syndromes'] for x in rows for t in x['transcripts']) if config['decoder']=='joint_order3' else 0}
    return {'scope':SCOPE,'empirical_error':{'fails':sum(x['errors'][config['decoder']] for x in rows),'shots':sum(x['shots'] for x in rows)},'strata':{x['basis']+'_'+x['p']:{'fails':x['errors'][config['decoder']],'shots':x['shots']} for x in rows},'resources':res,'artifacts':{'joint.json':sha(p)}}
def stripped(rows):
    return [{**x,'transcripts':[{k:v for k,v in t.items() if k!='timings_ns'} for t in x['transcripts']]} for x in rows]
def verify(config,seed,receipt,output_dir):
    try:
        p=Path(output_dir)/'joint.json';data=json.loads(p.read_bytes())
        if data['scope']!=SCOPE or data['config']!=config or data['seed']!=seed or data['source_pins']!={str(p.relative_to(WORK)):sha(p) for p in source_paths()}:return False
        if receipt!=result(config,data['rows'],data['resources'],p):return False
        rows,res=run(config['geometry'],seed)
        return stripped(rows)==stripped(data['rows']) and res==data['resources']
    except Exception:return False
if __name__=='__main__':
    for s in (202701031701,202701031711):
      for g in ('planar_pair','twisted'):
        p=HOME/'results'/str(s)/g
        r=evaluate(dict(geometry=g,decoder='joint_order3'),s,p)
        print(s,g,r,flush=True)
