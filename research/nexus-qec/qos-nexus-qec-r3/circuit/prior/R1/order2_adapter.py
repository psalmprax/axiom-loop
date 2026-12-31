"""Exact integer categorical order-two posterior + actual pinned AXIOM-GTC adapter.

Uses the complete deterministic d3 event catalogue. Not an arbitrary decoder,
not an unconditional full-order MAP proof. Heldout actual circuit sampling
measures all faults; unlisted syndromes fall back to correlated MWPM.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,subprocess,time
from collections import defaultdict
import numpy as np
import pymatching
from scipy.stats import beta,binomtest
from circuit_noise import circuit,sha
ROOT=Path(__file__).resolve().parents[2]
GTC=ROOT/'qos-nexus/repos/axiom-gtc'
PINS={'src/axiom_gtc/categorical_order_decoder.py':'23b119671bd5111a77b7d384c91185a8ddbe6334a3d87acab3a2dd68de156866',
      'native/correlated_detector/order3.cpp':'ef44d9ccf07f9fbf5d0b0e4ca27387f3f503ad484262ba7f5143f32c4ef69ff7'}
COMMIT='eed94a2069f0011530ac3030bf68c30ec777ab29'
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_gtc():
 assert subprocess.check_output(['git','-C',str(GTC),'rev-parse','HEAD'],text=True).strip()==COMMIT
 for p,v in PINS.items():assert h(GTC/p)==v
 spec=importlib.util.spec_from_file_location('gtc_categorical_actual',GTC/'src/axiom_gtc/categorical_order_decoder.py')
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def table(events):
    a=np.asarray(events,dtype=np.uint32);ids=a[:,0];domain=a[:,1];dets=a[:,2];logical=a[:,3]
    keys={0,*map(int,dets)}
    for i in range(len(a)-1):
        m=ids[i+1:]!=ids[i];keys.update(map(int,dets[i]^dets[i+1:][m]))
    unique=np.array(sorted(keys),np.uint32)
    mass=np.zeros((len(unique),2),np.int64)
    mass[0,0]=225*999*999
    indices=np.searchsorted(unique,dets)
    np.add.at(mass,(indices,logical),999*(225//domain).astype(np.int64))
    for i in range(len(a)-1):
        m=ids[i+1:]!=ids[i];ds=dets[i]^dets[i+1:][m];ls=logical[i]^logical[i+1:][m]
        j=np.searchsorted(unique,ds);w=225//(domain[i]*domain[i+1:][m])
        np.add.at(mass,(j,ls),w.astype(np.int64))
    pred=(mass[:,1]>mass[:,0]).astype(np.uint8)
    return unique,mass,pred

def run(b,path,shots=1000000):
    t=time.perf_counter();cat=json.loads(Path(path).read_text());events=cat['event_catalogue'];a=np.asarray(events,dtype=np.uint32)
    assert cat['passed'] and cat['basis']==b and cat['event_sha256']==hashlib.sha256(a.tobytes()).hexdigest()
    c,_=circuit(b,3);assert sha(c)==cat['circuit_sha256'];dem=c.detector_error_model(decompose_errors=True)
    ordinary=pymatching.Matching.from_detector_error_model(dem)
    corr=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    keys,mass,pred=table(events)
    assert len(keys)==cat['distinct_pair_syndromes_decoded']
    # Use actual GTC source on exact same locations/outcomes. GTC includes
    # nonzero-signature categorical paths; zero-signature physical faults
    # are an explicit scope difference from our integer physical-order table.
    loc=[defaultdict(float) for _ in range(cat['categorical_locations'])]
    for i,d,s,v in events:loc[i][s,v]+=.001/d
    mod=load_gtc();gtc=mod.CategoricalOrderDecoder(24,1,loc,order=2)
    gpred=[];statuses=defaultdict(int)
    for k in keys:
        v,conf,paths,checks,status=gtc.decode(int(k));statuses[status]+=1;gpred.append(v if status==0 else 255)
    gtc.close();gpred=np.asarray(gpred,np.uint8)
    mismatch=int(((gpred!=pred)&(gpred!=255)).sum())
    # Exact low-order success, and no loss of all one-fault guarantees.
    single_indices=np.searchsorted(keys,a[:,2]);single=pred[single_indices]!=a[:,3]
    weighted_failure_mass=int(np.minimum(mass[:,0],mass[:,1]).sum())
    # all no/single/double weights are exact integers at p=.001 scaled by
    # 225*(1-p)^(L-2)*p^2/225; integer denominator avoids floating ties.
    sg=255!=gpred[single_indices];gtc_single=int((sg&(gpred[single_indices]!=a[:,3])).sum())
    counts={k:0 for k in ('ordinary','correlated','integer_order2','gtc_order2','single_guard_corr')}
    paired={k:[0,0] for k in ('integer_vs_ordinary','integer_vs_correlated','gtc_vs_ordinary','guard_vs_correlated')}
    unlisted=0;fallback=0
    seed=20270101201455+(100 if b=='z' else 0);s=c.compile_detector_sampler(seed=seed)
    dh=hashlib.sha256();oh=hashlib.sha256();ph={k:hashlib.sha256() for k in counts};timens={k:0 for k in counts}
    singles={}
    for i,d,sig,v in events:
        if sig in singles:assert singles[sig]==v
        singles[sig]=v
    sk=np.array(sorted(singles),np.uint32);sv=np.array([singles[k] for k in sk],np.uint8)
    for i in range(0,shots,8192):
        ds,obs=s.sample(min(8192,shots-i),separate_observables=True,bit_packed=True)
        dh.update(ds.tobytes());oh.update(obs.tobytes());actual=obs[:,0]
        tt=time.perf_counter_ns();p0=ordinary.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True)[:,0];timens['ordinary']+=time.perf_counter_ns()-tt
        tt=time.perf_counter_ns();p1=corr.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0];timens['correlated']+=time.perf_counter_ns()-tt
        tt=time.perf_counter_ns();k=ds[:,0].astype(np.uint32)|(ds[:,1].astype(np.uint32)<<8)|(ds[:,2].astype(np.uint32)<<16)
        ix=np.searchsorted(keys,k);ix=np.minimum(ix,len(keys)-1);known=keys[ix]==k
        p2=np.where(known,pred[ix],p1);unlisted+=int((~known).sum());timens['integer_order2']+=time.perf_counter_ns()-tt
        tt=time.perf_counter_ns();known_g=known&(gpred[ix]!=255);p3=np.where(known_g,gpred[ix],p1);fallback+=int((~known_g).sum());timens['gtc_order2']+=time.perf_counter_ns()-tt
        tt=time.perf_counter_ns();j=np.minimum(np.searchsorted(sk,k),len(sk)-1);p4=np.where(sk[j]==k,sv[j],p1);timens['single_guard_corr']+=time.perf_counter_ns()-tt
        failures={}
        for name,p in zip(counts,(p0,p1,p2,p3,p4)):
            ph[name].update(p.tobytes());failures[name]=p!=actual;counts[name]+=int(failures[name].sum())
        for name,a0,a1 in [('integer_vs_ordinary','ordinary','integer_order2'),('integer_vs_correlated','correlated','integer_order2'),('gtc_vs_ordinary','ordinary','gtc_order2'),('guard_vs_correlated','correlated','single_guard_corr')]:
            x=failures[a0];y=failures[a1];paired[name][0]+=int((x&~y).sum());paired[name][1]+=int((y&~x).sum())
    upper={k:float(beta.ppf(1-.05/10,v+1,shots-v)) for k,v in counts.items()}
    paired_results={k:{'baseline_only':v[0],'candidate_only':v[1],'one_sided_pvalue':float(binomtest(v[0],sum(v),p=.5,alternative='greater').pvalue) if sum(v) else 1.} for k,v in paired.items()}
    return {'passed':True,'basis':b,'distance':3,'shots':shots,'seed':seed,'circuit_sha256':sha(c),'catalogue_sha256':h(path),
        'integer_table_entries':len(keys),'integer_table_sha256':hashlib.sha256(keys.tobytes()+mass.tobytes()+pred.tobytes()).hexdigest(),
        'integer_single_failed':int(single.sum()),'gtc_single_failed_on_supported':gtc_single,'gtc_single_unsupported':int((~sg).sum()),
        'integer_optimal_weighted_failure_mass_den225':weighted_failure_mass,'gtc_vs_integer_table_disagreements':mismatch,
        'gtc_status_counts':{str(k):v for k,v in statuses.items()},'gtc_commit':COMMIT,'gtc_source_pins':PINS,
        'counts':counts,'simultaneous_95_upper_each':upper,'paired_tests':paired_results,'paired_alpha_each':.05/8,
        'unlisted_integer_fallback_shots':unlisted,'gtc_fallback_shots':fallback,'syndrome_sha256':dh.hexdigest(),'actual_sha256':oh.hexdigest(),
        'prediction_hashes':{k:v.hexdigest() for k,v in ph.items()},'decode_ns':timens,'wall_seconds':time.perf_counter()-t,
        'scope':'exact integer MAP conditional on <=2 distinct physical categorical fault locations, not full-order MAP; actual pinned GTC nonzero-signature order2 compared on same catalogue; heldout full fault circuit samples, correlated fallback; no10M bound'}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--basis',choices=['x','z'],required=True);p.add_argument('--catalogue',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--shots',type=int,default=1000000)
 a=p.parse_args();r=run(a.basis,a.catalogue,a.shots);a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True))
