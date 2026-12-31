"""Independent actual deterministic categorical-fault injections for d31 native-X circuit."""
from pathlib import Path
from collections import Counter
import json,hashlib,random,itertools
import numpy as np
import stim
from schedule import optimized_circuit
from pair_projection import project_locations
P=Path(__file__).parent
def run(b,d):
 c,loc=optimized_circuit(b,d);q,ids,info,rows=project_locations(c)
 ops=list(c);descriptors=[];by={1:[],3:[],15:[]}
 for i in range(len(ops)-1,-1,-1):
  a=ops[i];ts=[v.value for v in a.targets_copy()]
  if a.name in ('X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'):
   dom={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15}[a.name]
   stride=2 if dom==15 else 1
   for slot in range(0,len(ts),stride):
    by[dom].append(len(descriptors));descriptors.append((i,a.name,tuple(ts[slot:slot+stride]),dom))
 assert len(descriptors)==len(rows)
 rng=random.Random(310132+(b=='z'));total=0;selected=[]
 pauli={'X':stim.target_x,'Y':stim.target_y,'Z':stim.target_z}
 for dom in (1,3,15):
  for k in rng.sample(by[dom],2):
   i,op,targets,_=descriptors[k];got=Counter()
   patterns=[op[0]] if dom==1 else list('XYZ') if dom==3 else [a+b for a,b in itertools.product('IXYZ',repeat=2) if a+b!='II']
   pre=c[:i].without_noise();post=c[i+1:].without_noise()
   for pattern in patterns:
    inj=pre.copy();inj.append('E',[pauli[ch](v) for ch,v in zip(pattern,targets) if ch!='I'],1);inj+=post
    ds,obs=inj.compile_detector_sampler(seed=310132+total).sample(2,separate_observables=True)
    assert np.array_equal(ds[0],ds[1]) and np.array_equal(obs[0],obs[1])
    sig=tuple(np.flatnonzero(ds[0,ids]).tolist());l=int(obs[0,0]);total+=1
    if sig:got[sig,l]+=15//dom
    else:assert not l
   assert dict(got)==rows[k],(b,dom,i,targets)
   selected.append({'instruction':i,'targets':targets,'domain':dom,'profile_match':True})
 csha=hashlib.sha256(str(c).encode()).hexdigest();r=json.loads((P/f'optimized-{b}{d}.json').read_text());assert csha==r['r1_circuit_sha256']
 return {'passed':True,'basis':b,'distance':d,'circuit_sha256':csha,'physical_location_samples':selected,'actual_categorical_injections':total,'signed_independent_repeats':2*total,'scope':'selected actual physical locations (two per domain) complete categorical alternatives, deterministic physical Pauli insertion and direct Stim detector simulation; not full d31 census'}
if __name__=='__main__':
 ans=[run(b,31) for b in 'xz']
 (P/'independent-injections.json').write_text(json.dumps(ans,indent=2,sort_keys=True));print(json.dumps(ans))
