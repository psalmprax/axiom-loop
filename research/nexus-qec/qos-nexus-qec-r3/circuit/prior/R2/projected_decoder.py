"""Actual projected weighted integer MWPM; controls and fresh circuit readout."""
import argparse,hashlib,json,time,sys
from pathlib import Path
import numpy as np
import pymatching
from scipy.stats import beta
from projected_bound import full_circuit,ROOT
def matching(g):
    m=pymatching.Matching()
    for a,b,l,num,w,top in g['graph']:
        m.add_edge(a,b,fault_ids={0} if l else set(),weight=w)
    m.set_boundary_nodes(set(g['boundary0']+g['boundary1']))
    assert m.num_detectors==g['projected_detectors'] and m.num_fault_ids==1
    return m
def pack_project(ds,ids):
    bits=np.unpackbits(ds,axis=1,bitorder='little')[:,ids]
    return np.packbits(bits,axis=1,bitorder='little')
def run(graph,shots=20000):
    t=time.perf_counter();g=json.loads(Path(graph).read_text());b=g['basis'];d=g['distance'];c,_=full_circuit(b,d)
    assert hashlib.sha256(str(c).encode()).hexdigest()==g['circuit_sha256']
    m=matching(g);seed=20270101230111+d+(100 if b=='z' else 0);s=c.compile_detector_sampler(seed=seed)
    h=hashlib.sha256();o=hashlib.sha256();p=hashlib.sha256();fails=0
    for i in range(0,shots,4096):
        ds,obs=s.sample(min(4096,shots-i),separate_observables=True,bit_packed=True)
        a=pack_project(ds,g['selected_detector_ids'])
        pred=m.decode_batch(a,bit_packed_shots=True,bit_packed_predictions=True)
        fails+=int(np.any(pred!=obs,axis=1).sum());h.update(a.tobytes());o.update(obs.tobytes());p.update(pred.tobytes())
    row={'passed':True,'basis':b,'distance':d,'shots':shots,'seed':seed,'failures':fails,'one_sided_upper_alpha_0.0125':float(beta.ppf(1-.0125,fails+1,shots-fails)),
         'projected_syndrome_sha256':h.hexdigest(),'actual_sha256':o.hexdigest(),'prediction_sha256':p.hexdigest(),'graph_sha256':hashlib.sha256(Path(graph).read_bytes()).hexdigest(),
         'scope':'actual projected integer-weight MWPM, separate decoder from full correlated matching; finite shots do not certify joint probability'}
    if d==3:
        cat=json.loads((ROOT/f'qos-nexus-qec/circuit/census-{b}.json').read_text())
        assert cat['circuit_sha256']==g['circuit_sha256'];events=np.array(cat['event_catalogue'],np.uint32)
        ids=events[:,0];dom=events[:,1];logical=events[:,3];x=np.zeros(len(events),np.uint32)
        for j,k in enumerate(g['selected_detector_ids']):x|=((events[:,2]>>k)&1)<<j
        def decode(z):
            zz=np.ascontiguousarray(z,dtype='<u4').view(np.uint8).reshape(-1,4)
            return m.decode_batch(np.ascontiguousarray(zz[:,:2]),bit_packed_shots=True,bit_packed_predictions=True)[:,0]
        single=decode(x)!=logical;total=bad=weighted=0
        keys=set(x.tolist())
        for i in range(len(x)-1):
            mask=ids[i+1:]!=ids[i];keys.update((x[i]^x[i+1:][mask]).tolist())
        k=np.array(sorted(keys),np.uint32);v=decode(k)
        for i in range(len(x)-1):
            mask=ids[i+1:]!=ids[i];p0=x[i]^x[i+1:][mask];l0=logical[i]^logical[i+1:][mask];j=np.searchsorted(k,p0)
            assert np.array_equal(k[j],p0)
            f=v[j]!=l0;total+=len(f);bad+=int(f.sum());weighted+=int((225//(dom[i]*dom[i+1:][mask]))[f].sum())
        assert total==cat['totals']['double_alternatives']
        row['exact_d3_controls']={'single_alternatives':len(x),'single_failed':int(single.sum()),'double_distinct_location_pairs':total,'double_failed':bad,'double_weighted_coefficient_den225':weighted,
          'catalogue_sha256':hashlib.sha256((ROOT/f'qos-nexus-qec/circuit/census-{b}.json').read_bytes()).hexdigest()}
    row['wall_seconds']=time.perf_counter()-t;return row
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('graph',type=Path);p.add_argument('--shots',type=int,default=20000);p.add_argument('--out',required=True,type=Path)
 a=p.parse_args();r=run(a.graph,a.shots);a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True))
