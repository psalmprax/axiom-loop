"""Scoped native posterior decoder for supplied compatible Stim circuit."""
from study import *
def decode_circuit(c,syndromes,seed=202612318999,*,direct_check=True):
    """Return matched predictions (no observed-logical label input).
    Circuit must be flattened Clifford, <=126 detectors and one observable,
    independent Pauli channels with total odds k/999 (k∈1..4).
    Unsupported channels, signatures, or graph decompositions are refused.
    """
    if not isinstance(c,stim.Circuit) or c.num_detectors<1 or c.num_detectors>126 or c.num_observables!=1:
        raise ValueError('unsupported detector ABI')
    c=c.flattened()
    allowed={'QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS','TICK','R','RX','H','CX','M','MX','MR','MRX','X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'}
    if any(inst.name not in allowed for inst in c):raise ValueError('unsupported circuit gate/noise')
    if not isinstance(syndromes,np.ndarray) or syndromes.dtype!=np.uint8 or syndromes.ndim!=2 or syndromes.shape[1]!=(c.num_detectors+7)//8:
        raise ValueError('expected packed uint8 syndrome rows')
    if not len(syndromes):raise ValueError('empty batch')
    dem=c.detector_error_model(decompose_errors=True)
    baseline=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    p1=baseline.decode_batch(syndromes,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0]
    loc,raw,info=catalogue(c,seed)
    rows,idx=np.unique(syndromes,axis=0,return_inverse=True)
    queries=[int.from_bytes(r.tobytes(),'little') for r in rows]
    masses,stats=cpp_mass(c.num_detectors,loc,queries)
    mass=np.array([[m[0]>0 or m[1]>0,m[1]>m[0],m[2]>0 or m[3]>0,m[3]>m[2]] for m in masses],dtype=np.uint8)
    p2=np.where(mass[:,0][idx],mass[:,1][idx],p1)
    p3=np.where(mass[:,2][idx],mass[:,3][idx],p1)
    return {'correlated':p1,'order2':p2,'order3':p3,'catalogue':info,'stats':stats,'unique_syndromes':len(queries)}
