"""Fresh unlabeled syndrome-cache and exact per-query parity split acceleration."""
import json,sys,hashlib,time,subprocess
from pathlib import Path
from statistics import median
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;BASE=ROOT/'qos-nexus-qec-r5/decoder'
sys.path.insert(0,str(BASE));from study import *
from scipy.stats import beta,binomtest
OLD_PINS={'order3.cpp':'c24140c6248204786cd427126f81b07a30abfff90dff975d37be465938f57dd4','order3_unpruned.cpp':'19ca45c4e45e73f10950caaef5a52c498fac4193ee37c84474b958c5a74081bf','study.py':'fe6c6a85107dc339f597f5d793d52387bb02c192a92651d861fb8f322606319c','receipt.json':'e1fd513061373654f932eacfa2f802c07ede34a8c00d114b8c0312cd0cf74d09'}
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def call(exe,N,loc,qs):
    if not qs:return [],''
    lines=[f'{N} {len(loc)} {len(qs)} {DEN}']
    for f in loc:
        lines.append(str(len(f)));lines.extend(f'{keystr(k)} {v}' for k,v in sorted(f.items()))
    lines.extend(keystr(x) for x in qs)
    p=subprocess.run([str(exe)],input='\n'.join(lines)+'\n',text=True,capture_output=True,check=True)
    masses=[tuple(map(int,x.split())) for x in p.stdout.splitlines()]
    if len(masses)!=len(qs) or any(len(m)!=4 or min(m)<0 for m in masses):raise ValueError('bad posterior mass')
    return masses,p.stderr.strip()
def model_id(c,loc):
    return digest({'circuit_sha256':strsha(c),'catalogue_sha256':digest([sorted(f.items()) for f in loc]),'denominator':DEN,'order':3,'source_sha256':sha(HERE/'fast_order3.cpp')})
def build(path,c,loc,qs):
    masses,stats=call(HERE/'fast_order3',c.num_detectors,loc,qs)
    obj={'schema':'qos.exact-posterior-cache.v1','model_id':model_id(c,loc),'source_receipt_sha256':OLD_PINS['receipt.json'],'entries':[[k,*m] for k,m in zip(qs,masses)]}
    path.write_bytes(canonical(obj)+b'\n')
    return sha(path),stats
def load(path,pin,c,loc):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:raise ValueError('untrusted cache bytes')
    obj=json.loads(raw)
    if obj['schema']!='qos.exact-posterior-cache.v1' or obj['model_id']!=model_id(c,loc) or obj['source_receipt_sha256']!=OLD_PINS['receipt.json']:raise ValueError('cache model identity mismatch')
    rows=obj['entries'];out={}
    for k,*v in rows:
        if type(k)!=int or not 0<=k<(1<<c.num_detectors) or k in out or len(v)!=4 or any(type(x)!=int or x<0 for x in v):raise ValueError('malformed cache')
        out[k]=tuple(v)
    return out
def fetch(cache,c,loc,qs):
    miss=[k for k in qs if k not in cache]
    a,stats=call(HERE/'fast_order3',c.num_detectors,loc,miss)
    m=dict(zip(miss,a));return [cache[k] if k in cache else m[k] for k in qs],len(miss),stats
def rows(ds):
    u,inv=np.unique(ds,axis=0,return_inverse=True)
    return [int.from_bytes(r.tobytes(),'little') for r in u],inv
def classify(masses,inv,fallback):
    a=np.array([[m[0]>0 or m[1]>0,m[1]>m[0],m[2]>0 or m[3]>0,m[3]>m[2]] for m in masses],dtype=np.uint8)
    return np.where(a[:,0][inv],a[:,1][inv],fallback),np.where(a[:,2][inv],a[:,3][inv],fallback)
def study():
    for k,v in OLD_PINS.items():
        if sha(BASE/k)!=v:raise ValueError('frozen decoder changed')
    c=stress_circuit('z',5);N=c.num_detectors
    st=time.perf_counter_ns();loc,raw,info=catalogue(c,202612318911);catalogue_ns=time.perf_counter_ns()-st
    # Fresh independent warmup and holdout seeds, no logical labels supplied
    # to warmup/cache construction or mass prediction.
    warm,ignored=c.compile_detector_sampler(seed=202612318912).sample(100000,separate_observables=True,bit_packed=True)
    del ignored
    hold,obs=c.compile_detector_sampler(seed=202612318913).sample(125000,separate_observables=True,bit_packed=True);obs=obs[:,0]
    st=time.perf_counter_ns();wq,_=rows(warm);warm_group_ns=time.perf_counter_ns()-st
    cachefile=HERE/'warm-cache.json'
    st=time.perf_counter_ns();pin,wstats=build(cachefile,c,loc,wq);warm_build_ns=time.perf_counter_ns()-st
    st=time.perf_counter_ns();cache=load(cachefile,pin,c,loc);load_ns=time.perf_counter_ns()-st
    # Independent exact replay: original decoder on all fresh holdout queries.
    st=time.perf_counter_ns();hq,inv=rows(hold);group_ns=time.perf_counter_ns()-st
    st=time.perf_counter_ns();original,oldstats=call(BASE/'order3',N,loc,hq);original_ns=time.perf_counter_ns()-st
    st=time.perf_counter_ns();fast,faststats=call(HERE/'fast_order3',N,loc,hq);fast_ns=time.perf_counter_ns()-st
    if fast!=original:raise ValueError('fast mass mismatch')
    st=time.perf_counter_ns();cached,miss,cstats=fetch(cache,c,loc,hq);cached_ns=time.perf_counter_ns()-st
    if cached!=original:raise ValueError('cache mass mismatch')
    hits=len(hq)-miss;shot_hits=sum(k in cache for k in (hq[int(i)] for i in inv))
    # Verify original cache source prior artifact binding + adversarial mutation.
    tampered=HERE/'tampered.json';obj=json.loads(cachefile.read_text());obj['entries'][0][1]+=1;tampered.write_bytes(canonical(obj)+b'\n')
    try:load(tampered,pin,c,loc)
    except ValueError:pass
    else:raise ValueError('tamper accepted')
    tampered.unlink()
    # Strong matched ordinary/correlated predictions.
    dem=c.detector_error_model(decompose_errors=True);corr=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    st=time.perf_counter_ns();pred_corr=corr.decode_batch(hold,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0];corr_ns=time.perf_counter_ns()-st
    st=time.perf_counter_ns();p2,p3=classify(original,inv,pred_corr);classify_ns=time.perf_counter_ns()-st
    _,pp=classify(cached,inv,pred_corr);assert np.array_equal(p3,pp)
    errs={k:int((v!=obs).sum()) for k,v in [('correlated',pred_corr),('order2',p2),('order3',p3)]};pairs={}
    for k,pred in [('correlated',pred_corr),('order2',p2)]:
        a=int(((pred!=obs)&(p3==obs)).sum());b=int(((pred==obs)&(p3!=obs)).sum())
        pairs[k]={'baseline_only':a,'candidate_only':b,'p_one_sided':float(binomtest(a,a+b,.5,alternative='greater').pvalue) if a+b else 1.}
    out={'passed':True,'problem_id':PROBLEM,'scope':'d5 stressed Z repeated circuit, exact truncated physical order3; fresh unlabeled warmup cache, no model advantage extrapolation',
       'original_source_pins':OLD_PINS,'fast_source_sha256':sha(HERE/'fast_order3.cpp'),'cache_sha256':pin,'cache_bytes':cachefile.stat().st_size,
       'model_id':model_id(c,loc),'warmup_shots':len(warm),'holdout_shots':len(hold),'warmup_seed':202612318912,'holdout_seed':202612318913,
       'warmup_unique':len(wq),'holdout_unique':len(hq),'unique_hits':hits,'shot_hits':int(shot_hits),'misses':miss,
       'all_integer_mass_rows_equal':True,'tampered_cache_refused':True,'errors':errs,'paired':pairs,'catalogue':info,
       'timings_ns':{'catalogue':catalogue_ns,'warmup_group':warm_group_ns,'warmup_build':warm_build_ns,'load':load_ns,'holdout_group':group_ns,'original':original_ns,'fast_cold':fast_ns,'fast_cached':cached_ns,'correlated':corr_ns,'classify':classify_ns,
          'cold_original_incl_catalogue_group_classify':original_ns+catalogue_ns+group_ns+classify_ns,
          'fast_cold_incl_catalogue_group_classify':fast_ns+catalogue_ns+group_ns+classify_ns,
          'cache_first_warmup_and_holdout':catalogue_ns+warm_group_ns+warm_build_ns+load_ns+group_ns+cached_ns+classify_ns,
          'cache_amortized_holdout':group_ns+cached_ns+classify_ns},
       'warmup_stats':wstats,'original_stats':oldstats,'fast_stats':faststats,'cached_stats':cstats,
       'holdout_syndrome_sha256':hashlib.sha256(hold.tobytes()).hexdigest(),'holdout_observable_sha256':hashlib.sha256(obs.tobytes()).hexdigest(),
       'prediction_sha256':hashlib.sha256(p3.tobytes()).hexdigest()}
    (HERE/'receipt.json').write_bytes(canonical(out)+b'\n')
    print(json.dumps({k:v for k,v in out.items() if k not in ('catalogue','original_source_pins')},indent=2))
if __name__=='__main__':study()
