"""Independent exact detector signatures from undecomposed Stim DEM, actual decoder fault tests."""
from run import P,circuit,sha
import json,random,hashlib
import stim,pymatching,numpy as np

def run():
 results=[]
 for d in (4,6,8):
  for b in 'xz':
   c=circuit(d,b,.001,d);raw=c.detector_error_model(decompose_errors=False).flattened();graph=c.detector_error_model(decompose_errors=True);mat=pymatching.Matching.from_detector_error_model(graph,enable_correlations=True)
   masks=[];width=(c.num_detectors+7)//8;ow=(c.num_observables+7)//8
   for ins in raw:
    if ins.type!='error':continue
    s=0;o=0
    for t in ins.targets_copy():
     if t.is_relative_detector_id():s^=1<<t.val
     elif t.is_logical_observable_id():o^=1<<t.val
     else:raise ValueError(t)
    masks.append((s,o))
   unique=sorted(set(masks));assert len(unique)==len(masks) # Stim merged identical signatures
   def evaluate(rows):
    syn=np.frombuffer(b''.join(s.to_bytes(width,'little')for s,o in rows),dtype=np.uint8).reshape(len(rows),width);obs=np.frombuffer(b''.join(o.to_bytes(ow,'little')for s,o in rows),dtype=np.uint8).reshape(len(rows),ow)
    pred=mat.decode_batch(syn,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True);bad=(pred!=obs).any(axis=1)
    return dict(cases=len(rows),failures=int(bad.sum()),signature_sha256=hashlib.sha256(syn.tobytes()+obs.tobytes()).hexdigest(),pred_sha256=hashlib.sha256(pred.tobytes()).hexdigest())
   sing=evaluate(unique);assert not sing['failures'];rng=random.Random(631916+d*2+(b=='z'));pairs=[]
   if d>=6:
    for _ in range(16000):
     (s,o),(a,k)=rng.sample(unique,2);pairs.append((s^a,o^k))
   pair=evaluate(pairs) if pairs else None
   results.append(dict(d=d,basis=b,undecomposed_dem_sha256=sha(str(raw)),unique_fault_signatures=len(unique),single=sing,pair_random=pair));print(results[-1],flush=True)
 (P/'faults.json').write_text(json.dumps(dict(passed=True,scope='Actual noisy-circuit undecomposed DEM signatures; aggregate signature not individual physical fault location. Exhaust all unique nontrivial single signatures, sample 16k distinct-entry pairs each for d6,8. No assumption independence of graph-decomposed edges.',rows=results),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
