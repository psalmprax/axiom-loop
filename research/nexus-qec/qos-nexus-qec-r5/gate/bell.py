"""Two-patch transversal logical Bell preparation under R4 physical noise model."""
import argparse,hashlib,itertools,json
from pathlib import Path
import numpy as np
import stim,pymatching
from scipy.stats import beta
from schedule import noisy
def h(s):return hashlib.sha256(str(s).encode()).hexdigest()
def patch(d):
 s=stim.Circuit.generated('surface_code:rotated_memory_x',distance=d,rounds=d).flattened()
 coords={q:tuple(map(int,c)) for q,c in s.get_final_qubit_coordinates().items()}
 data=sorted(q for q,(x,y) in coords.items() if x%2 and y%2);anc=sorted(set(coords)-set(data))
 xs={t.value for i in s if i.name=='H' for t in i.targets_copy()}
 layers=[]
 for i in s:
  if i.name=='CX':layers.append([t.value for t in i.targets_copy()])
  if i.name=='MR':break
 assert len(layers)==4 and len(data)==d*d and len(anc)==d*d-1
 # Use actual Stim generator observable readout data sets in respective basis.
 logical={}
 for b in 'xz':
  c=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=d).flattened()
  final=[]
  for i in c:
   if i.name in ('M','MX'):final.extend(t.value for t in i.targets_copy())
   if i.name=='OBSERVABLE_INCLUDE':logical[b]=[final[t.value] for t in i.targets_copy()]
  assert set(logical[b])<=set(data) and len(logical[b])==d
 return coords,data,anc,xs,layers,logical
def build(d,b,direct,include_gate=True,wrong_boundary=False):
 coords,data,anc,xs,layers,logical=patch(d);off=max(coords)+1;c=stim.Circuit()
 for j in (0,1):
  for q,(x,y) in coords.items():c.append('QUBIT_COORDS',[q+j*off],[x+j*(2*d+2),y])
 c.append('RX',data);c.append('R',[q+off for q in data])
 for j in (0,1):
  for basis,ts in itertools.groupby(anc,lambda q:direct and q in xs):
   c.append('RX' if basis else 'R',[q+j*off for q in ts])
 c.append('TICK');m=0;last={};gate_tick=0
 def det(j,q,r,inds):
  x,y=coords[q];c.append('DETECTOR',[stim.target_rec(k-m) for k in inds],[x+j*(2*d+2),y,r])
 for r in range(2*d):
  if r==d:
   if include_gate:c.append('CX',[z for q in data for z in (q,q+off)])
   c.append('TICK');gate_tick=1
  if not direct:
   c.append('H',[q+j*off for j in (0,1) for q in sorted(xs)]);c.append('TICK')
  for layer in layers:
   c.append('CX',[q+j*off for j in (0,1) for q in layer]);c.append('TICK')
  if not direct:
   c.append('H',[q+j*off for j in (0,1) for q in sorted(xs)]);c.append('TICK')
  new={}
  for j in (0,1):
   for isx,ts in itertools.groupby(anc,lambda q:direct and q in xs):
    qq=list(ts);c.append('MRX' if isx else 'MR',[q+j*off for q in qq])
    for q in qq:new[j,q]=m;m+=1
  for j in (0,1):
   for q in anc:
    if r==0:
     if (q in xs)==(j==0):det(j,q,r,[new[j,q]])
    else:
     inds=[new[j,q],last[j,q]]
     # CNOT maps stabilizer bit of X control by XOR X target,
     # and Z target by XOR Z control. Other stabilizers unchanged.
     if r==d and include_gate and not wrong_boundary and ((j==0 and q in xs) or (j==1 and q not in xs)):inds.append(last[1-j,q])
     det(j,q,r,inds)
  last=new
  if r!=2*d-1:c.append('TICK')
 # Both logical data readouts in same basis, preserve stabilizer record and Bell parity.
 final={}
 for j in (0,1):
  c.append('MX' if b=='x' else 'M',[q+j*off for q in data])
  for q in data:final[j,q]=m;m+=1
 for j in (0,1):
  for q in anc:
   if (q in xs)!=(b=='x'):continue
   x,y=coords[q];support=[v for v in data if abs(coords[v][0]-x)==1 and abs(coords[v][1]-y)==1]
   assert len(support) in (2,4)
   det(j,q,2*d,[last[j,q]]+[final[j,v] for v in support])
 c.append('OBSERVABLE_INCLUDE',[stim.target_rec(final[j,q]-m) for j in (0,1) for q in logical[b]],[0])
 assert c.num_measurements==m
 return c
def fault_map(c):
    domains={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15}
    cases=[];nonzero=0;hyper=0;maxd=0;mapping={};ambiguous=0
    for e in c.explain_detector_error_model_errors():
        terms=[t.dem_target for t in e.dem_error_terms];ds=sorted(t.val for t in terms if t.is_relative_detector_id());l=sum(t.is_logical_observable_id() for t in terms)%2
        n=len(e.circuit_error_locations);nonzero+=n;hyper+=n*(len(ds)>2);maxd=max(maxd,len(ds));cases.append((ds,l,n))
        key=np.zeros(c.num_detectors,np.uint8);key[ds]=1;key=np.packbits(key,bitorder='little').tobytes()
        if key in mapping and mapping[key]!=l:ambiguous+=1
        mapping[key]=l
    total=0
    for i in c:
        if i.name in domains:
            n=len(i.targets_copy())//(2 if i.name=='DEPOLARIZE2' else 1);total+=n*domains[i.name]
    zero=total-nonzero;assert zero>=0
    empty=bytes((c.num_detectors+7)//8);assert mapping.get(empty,0)==0
    mapping[empty]=0
    assert ambiguous==0
    return cases,mapping,dict(total_pauli_alternatives=total,zero_detector_and_logical_alternatives=zero,nonzero_alternatives=nonzero,unique_nonzero_signatures=len(cases),hyperedge_alternatives=hyper,maximum_detectors_per_alternative=maxd,ambiguous_single_signatures=ambiguous)
def decoder(c):
    try:
        dem=c.detector_error_model(decompose_errors=True);strict=True
    except ValueError:
        strict=False;dem=c.detector_error_model(decompose_errors=True,ignore_decomposition_failures=True)
    filtered=stim.DetectorErrorModel();dropped=0;dropped_sum=0.
    for i in dem.flattened():
        if i.type=='error':
            n=0;bad=False
            for t in i.targets_copy():
                if t.is_separator():bad|=n>2;n=0
                elif t.is_relative_detector_id():n+=1
            if bad or n>2:
                dropped+=1;dropped_sum+=i.args_copy()[0];continue
        filtered.append(i)
    assert strict==(dropped==0)
    m=pymatching.Matching.from_detector_error_model(filtered,enable_correlations=True)
    assert m.num_detectors==c.num_detectors
    cases,mapping,census=fault_map(c)
    arr=np.zeros((len(cases),c.num_detectors),np.uint8)
    for k,(ds,l,n) in enumerate(cases):arr[k,ds]=1
    ordinary=m.decode_batch(arr,enable_correlations=True)[:,0]
    census['matching_failed_single_alternatives']=sum(n for p,(_,l,n) in zip(ordinary,cases) if p!=l)
    census['lookup_hybrid_failed_single_alternatives']=sum(n for ds,l,n in cases if mapping[np.packbits(np.isin(np.arange(c.num_detectors),ds),bitorder='little').tobytes()]!=l)
    return m,dem,mapping,census,dict(strict_decomposition=strict,unsupported_hyperedge_instructions=dropped,unsupported_instruction_probability_sum=dropped_sum,hybrid='exact complete single-fault signature lookup; approximate correlated graphlike fallback, unsupported terms omitted only from fallback, not simulation')
def execute(d,b,direct,shots,seed_base=20270104110000):
    ideal=build(d,b,direct)
    noiseless=ideal.compile_detector_sampler(seed=8000+d)
    ds,obs=noiseless.sample(256,separate_observables=True)
    assert not ds.any() and not obs.any()
    c,counts=noisy(ideal);m,dem,mapping,cc,decoder_info=decoder(c)
    sample=c.compile_detector_sampler(seed=seed_base+d*100+(b=='z')*10+int(direct));fails=0;fallback_fails=0;overrides=0;unc=0;digest=hashlib.sha256()
    for k in range(0,shots,4096):
        ds,obs=sample.sample(min(shots-k,4096),separate_observables=True,bit_packed=True)
        pred=m.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)
        fallback_fails+=int(np.sum(pred!=obs))
        for j,key in enumerate(ds):
            value=mapping.get(key.tobytes())
            if value is not None:
                overrides+=int(pred[j,0]!=value);pred[j,0]=value
        fails+=int(np.sum(pred!=obs));unc+=int(obs.sum());digest.update(ds.tobytes());digest.update(obs.tobytes());digest.update(pred.tobytes())
    return dict(basis=b,distance=d,direct_native_x=direct,counts=counts,physical_qubits=len(c.get_final_qubit_coordinates()),detectors=c.num_detectors,graphlike_distance=len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=True)),circuit_sha256=h(c),dem_sha256=h(dem),single_fault_census=cc,decoder=decoder_info,seed=seed_base+d*100+(b=='z')*10+int(direct),shots=shots,failures=fails,graphlike_fallback_failures=fallback_fails,overrides=overrides,uncorrected=unc,upper95=float(beta.ppf(.95,fails+1,shots-fails)),sample_sha256=digest.hexdigest())
def main(out,shots,seed_base):
 rows=[];negative=[]
 for b in 'xz':
    for name,args in [('missing_CNOT',dict(include_gate=False)),('old_temporal_detector_rule',dict(wrong_boundary=True))]:
     try:build(3,b,False,**args).detector_error_model()
     except ValueError:negative.append(dict(basis=b,control=name,refused=True))
     else:negative.append(dict(basis=b,control=name,refused=False))
 for d in (3,5):
  for b in 'xz':
   for direct in (False,True):
    row=execute(d,b,direct,shots,seed_base);rows.append(row);print(d,b,direct,row['single_fault_census'],row['failures'],flush=True)
    out.write_text(json.dumps(dict(scope='two-patch transversal CNOT Bell preparation, separate X/Z readout experiments, physical R4 location noise p=.001; direct assumes native X reset/readout. Correlated matching uses actual decomposed DEM, not exact hypergraph ML.',negative=negative,rows=rows),indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--shots',type=int,default=20000);p.add_argument('--seed-base',type=int,default=20270104110000);a=p.parse_args();main(a.out,a.shots,a.seed_base)
