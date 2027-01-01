"""Exact sparse dispatcher and externally pinned cache API, not trained ranker."""
from cache_study import *
def decode_fast(c,syndromes,cache_path=None,cache_sha256=None,seed=202612318914):
    if not isinstance(c,stim.Circuit) or not 1<=c.num_detectors<=126 or c.num_observables!=1:
        raise ValueError('unsupported detector ABI')
    c=c.flattened()
    allowed={'QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS','TICK','R','RX','H','CX','M','MX','MR','MRX','X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'}
    if any(inst.name not in allowed for inst in c):raise ValueError('unsupported circuit gate/noise')
    if not isinstance(syndromes,np.ndarray) or syndromes.dtype!=np.uint8 or syndromes.ndim!=2 or syndromes.shape[1]!=(c.num_detectors+7)//8 or not len(syndromes):
        raise ValueError('expected packed uint8 syndrome rows')
    loc,raw,info=catalogue(c,seed)
    cache={}
    if (cache_path is None)!=(cache_sha256 is None):raise ValueError('cache requires external SHA256 pin')
    if cache_path is not None:cache=load(cache_path,cache_sha256,c,loc)
    q,inv=rows(syndromes);m,miss,stats=fetch(cache,c,loc,q)
    corr=pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=True),enable_correlations=True)
    p=corr.decode_batch(syndromes,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0]
    p2,p3=classify(m,inv,p)
    return {'correlated':p,'order2':p2,'order3':p3,'unique_syndromes':len(q),'cache_misses':miss,'stats':stats}
