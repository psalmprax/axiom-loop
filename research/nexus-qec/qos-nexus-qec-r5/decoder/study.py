"""Exact order-three categorical physical-fault proposal, matched full noisy circuit."""
import hashlib,json,itertools,subprocess,sys,random,time,math,os
from pathlib import Path
from collections import defaultdict,Counter
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
DEP=ROOT/'qos-nexus-qec-r3/circuit/deps';OLD=ROOT/'qos-nexus-qec/circuit'
sys.path[:0]=[str(DEP),str(OLD)]
os.environ.setdefault('MPLCONFIGDIR','/tmp/mpl-r5-decoder')
import numpy as np,stim,pymatching
from scipy.stats import beta,binomtest
from circuit_noise import circuit
from fault_census import signature,paulis,P_GATE
PROBLEM='f98df877d33d4c09769c70c07ba445105d7e71d52ca947d010db630be5d1b588'
PINS={'circuit_noise.py':'fae285eae59304f565d0d0278e1b739a329a73fa6737f07a85be79b8e10cec1e','fault_census.py':'2fc5402ae892c7079a275eee21c17acb635df316cfdbdba0914e0677a745b329','order2_adapter.py':'b09ce37417821cd7da60ecf40d8863c7225c980fffc31478d4e89e0e69fb2ac9','census-x.json':'221cf9808a5423d04f2864ca5d6f16bbaf106ea42810bf232f16e4b7e13b7f22','census-z.json':'153e8e40a1edc37b64d0a8b13f76c24dbe1a1659f7fc3ba877207fdb8b879bbf'}
DEN=15*999
PLAN=[(d,b,noise,250000,202612318001+i) for i,(d,b,noise) in enumerate(itertools.product((3,5),('x','z'),('nominal','stress')))]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def strsha(x):return hashlib.sha256(str(x).encode()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def stress_circuit(b,d):
    src=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=d).flattened()
    active=set(src.get_final_qubit_coordinates());c=stim.Circuit();used=set();finished=set()
    ps={'gate':2/1001,'idle':3/1002,'reset':1/1000,'readout':4/1003}
    for inst in src:
        op=inst.name;ts=inst.targets_copy()
        if op=='TICK':
            idle=sorted(active-used-finished)
            if idle:c.append('DEPOLARIZE1',idle,ps['idle'])
            c.append(inst);used.clear();continue
        if op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS'):c.append(inst);continue
        q=[t.value for t in ts];assert not used.intersection(q);used.update(q)
        if op in ('R','RX'):
            c.append(inst);c.append('X_ERROR' if op=='R' else 'Z_ERROR',q,ps['reset'])
        elif op=='H':c.append(inst);c.append('DEPOLARIZE1',q,ps['gate'])
        elif op=='CX':c.append(inst);c.append('DEPOLARIZE2',q,ps['gate'])
        elif op in ('M','MX','MR','MRX'):
            c.append('X_ERROR' if op in ('M','MR') else 'Z_ERROR',q,ps['readout']);c.append(inst)
            if op in ('MR','MRX'):c.append('X_ERROR' if op=='MR' else 'Z_ERROR',q,ps['reset'])
            else:finished.update(q)
        else:raise ValueError(op)
    assert c.without_noise()==src
    return c
def catalogue(c,seed):
    N=c.num_detectors;explain={}
    for e in c.explain_detector_error_model_errors():
        s,l=signature([t.dem_target for t in e.dem_error_terms]);sig=s|(l<<N)
        for q in e.circuit_error_locations:
            assert len(q.stack_frames)==1 and q.flipped_measurement is None
            k=(q.stack_frames[0].instruction_offset,q.instruction_targets.target_range_start,paulis([p.gate_target for p in q.flipped_pauli_product]))
            assert k not in explain or explain[k]==sig
            explain[k]=sig
    loc=[];seen=set();raw=[];counts=Counter()
    for i,inst in enumerate(c):
        op=inst.name
        if op not in ('X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'):continue
        p=inst.gate_args_copy()[0];mul=round(999*p/(1-p))
        assert abs(p-mul/(999+mul))<1e-14 and mul in (1,2,3,4)
        qubits=[t.value for t in inst.targets_copy()];stride=2 if op=='DEPOLARIZE2' else 1
        if stride==2:opts=[x for x in itertools.product('IXYZ',repeat=2) if x!=('I','I')]
        elif op=='DEPOLARIZE1':opts=[(x,) for x in 'XYZ']
        else:opts=[(op[0],)]
        domain=len(opts);w=mul*(15//domain)
        for j in range(0,len(qubits),stride):
            f=defaultdict(int)
            for alt in opts:
                targets=[P_GATE[v](q) for v,q in zip(alt,qubits[j:j+stride]) if v!='I']
                k=(i,j,paulis(targets));seen.add(k)
                sig=explain.get(k,0);f[sig]+=w;raw.append((i,targets,sig,domain,len(loc)))
            loc.append(dict(f));counts[(mul,domain)]+=1
    assert set(explain)<=seen
    rng=random.Random(seed);control=raw if N==24 and len(raw)<2000 else rng.sample(raw,64)
    for i,targets,sig,_,_ in control:
        inj=c[:i].without_noise();inj.append('E',targets,1);inj+=c[i+1:].without_noise()
        ds,obs=inj.compile_detector_sampler(seed=seed).sample(2,separate_observables=True,bit_packed=True)
        assert np.all(ds==ds[0]) and np.all(obs==obs[0])
        assert int.from_bytes(ds[0].tobytes(),'little')|(int(obs[0,0])<<N)==sig
    return loc,raw,{'locations':len(loc),'physical_alternatives':len(raw),'zero_signature_alternatives':sum(x[2]==0 for x in raw),
        'direct_injection_cases':len(control),'odds_and_domain_counts':[[i,j,n] for (i,j),n in sorted(counts.items())]}
def keystr(x):return f'{x&((1<<64)-1)} {x>>64}'
def cpp_mass(N,loc,queries):
    lines=[f'{N} {len(loc)} {len(queries)} {DEN}']
    for f in loc:
        lines.append(str(len(f)))
        lines.extend(f'{keystr(k)} {v}' for k,v in sorted(f.items()))
    lines.extend(keystr(x) for x in queries)
    p=subprocess.run([str(OUT/'order3')],input='\n'.join(lines)+'\n',text=True,capture_output=True,check=True)
    masses=[tuple(map(int,x.split())) for x in p.stdout.splitlines()]
    assert len(masses)==len(queries) and all(len(m)==4 for m in masses)
    return masses,p.stderr.strip()
def run_panel(d,b,noise,shots,seed):
    c=circuit(b,d)[0] if noise=='nominal' else stress_circuit(b,d);N=c.num_detectors;dem=c.detector_error_model(decompose_errors=True)
    if N>126:raise ValueError('unsupported 128-bit signature')
    start=time.perf_counter_ns();loc,raw,info=catalogue(c,seed);catalogue_ns=time.perf_counter_ns()-start
    # Fresh matched full noisy circuit samples; all physical fault orders.
    sampler=c.compile_detector_sampler(seed=seed)
    ds,obs=sampler.sample(shots,separate_observables=True,bit_packed=True);obs=obs[:,0]
    ordm=pymatching.Matching.from_detector_error_model(dem)
    corr=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    st=time.perf_counter_ns();p0=ordm.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True)[:,0];ordinary_ns=time.perf_counter_ns()-st
    st=time.perf_counter_ns();p1=corr.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0];correlated_ns=time.perf_counter_ns()-st
    st=time.perf_counter_ns()
    rows,idx=np.unique(ds,axis=0,return_inverse=True)
    queries=[int.from_bytes(r.tobytes(),'little') for r in rows]
    single={s&((1<<N)-1) for i,targets,s,domain,l in raw}
    # Include every single fault syndrome as controls, even if not sampled.
    extras=sorted(single-set(queries));allq=queries+extras
    masses,stats=cpp_mass(N,loc,allq)
    mass=np.array([[m[0]>0 or m[1]>0,m[1]>m[0],m[2]>0 or m[3]>0,m[3]>m[2]] for m in masses],dtype=np.uint8)
    order2=np.where(mass[:len(queries),0][idx],mass[:len(queries),1][idx],p1)
    order3=np.where(mass[:len(queries),2][idx],mass[:len(queries),3][idx],p1)
    compute_ns=time.perf_counter_ns()-st
    qidx={q:i for i,q in enumerate(allq)}
    single_fail={str(k):sum(int(mass[qidx[s&((1<<N)-1)],k]!=(s>>N)) for i,targets,s,domain,l in raw) for k in (1,3)}
    preds={'ordinary':p0,'correlated':p1,'order2':order2,'order3':order3}
    fails={k:int((v!=obs).sum()) for k,v in preds.items()}
    paired={}
    for key in ('ordinary','correlated','order2'):
        base=preds[key]!=obs;candidate=order3!=obs
        a=int((base&~candidate).sum());z=int((~base&candidate).sum())
        paired[key]={'baseline_only_failure':a,'candidate_only_failure':z,'p_one_sided':float(binomtest(a,a+z,.5,alternative='greater').pvalue) if a+z else 1.0}
    alpha=.05/(2*len(PLAN)*4)
    ci={k:[float(beta.ppf(alpha,v,shots-v+1)) if v else 0.,float(beta.ppf(1-alpha,v+1,shots-v)) if v<shots else 1.] for k,v in fails.items()}
    return {'distance':d,'basis':b,'noise':noise,'shots':shots,'seed':seed,'detectors':N,'circuit_sha256':strsha(c),'dem_sha256':strsha(dem),
      'catalogue':info,'catalogue_sha256':digest([sorted(f.items()) for f in loc]),'unique_sample_syndromes':len(queries),
      'actual_cpp_stats':stats,'single_fault_failure_counts_order2_order3':single_fail,
      'fallback_order2':int((mass[:len(queries),0][idx]==0).sum()),'fallback_order3':int((mass[:len(queries),2][idx]==0).sum()),
      'failures':fails,'paired_order3':paired,'familywise_ci_alpha_each':alpha,'rate_ci':ci,
      'syndrome_sha256':hashlib.sha256(ds.tobytes()).hexdigest(),'observables_sha256':hashlib.sha256(obs.tobytes()).hexdigest(),
      'prediction_sha256':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in preds.items()},
      'timings_ns':{'catalogue':catalogue_ns,'ordinary':ordinary_ns,'correlated':correlated_ns,'order2_and3_joint':compute_ns}}
def run(indices=None):
    if json.loads((ROOT/'qos-nexus-qec-r5/campaign.json').read_text())['problem_id']!=PROBLEM:raise ValueError('campaign mismatch')
    for p,s in PINS.items():
        if sha(OLD/p)!=s:raise ValueError('source changed')
    chosen=range(len(PLAN)) if indices is None else indices;out=[]
    for i in chosen:
        row=run_panel(*PLAN[i]);row['plan_index']=i;out.append(row)
        (OUT/f'panel-{i}.json').write_text(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n')
        print(i, row['failures'],row['paired_order3'],row['timings_ns'],flush=True)
    return out
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--indices',nargs='+',type=int);a=p.parse_args();run(a.indices)
