"""Exact single-location Pauli sensitivity enumeration and independent bound.

The detector signature is propagated backwards through the complete actual
Clifford circuit. Stim's independently generated DEM support is compared.
For a fixed decoder, P(fail) <= sum bad single-alternative masses +
sum over distinct location pairs p_i*p_j (independence contract). This can be
vacuous for realistic hardware, which is reported, not concealed.
"""
from collections import defaultdict,Counter
from fractions import Fraction
import hashlib,json
import numpy as np
import stim
import pymatching
from apedp_dyn.nexus_qec_r10_hardware import verify


def require(ok,m):
    if not ok:raise ValueError(m)


def signatures(c):
    flat=c.flattened();n=flat.num_detectors;obs=flat.num_observables
    defs=[0]*flat.num_measurements;pos=det=0
    for op in flat:
        pos+=op.num_measurements
        if op.name in {"DETECTOR","OBSERVABLE_INCLUDE"}:
            k=det if op.name=="DETECTOR" else n+int(op.gate_args_copy()[0])
            for t in op.targets_copy():defs[pos+t.value]^=1<<k
            if op.name=="DETECTOR":det+=1
    require(det==n and pos==len(defs),"annotation census")
    x=[0]*flat.num_qubits;z=x.copy()
    locations=[];counter=Counter()
    def add(ops):
        positive=[(k,p) for k,p in ops if p]
        if positive:
            require(all(p>0 for _,p in positive) and sum(p for _,p in positive)<=1,"fault simplex")
            locations.append(positive);counter.update(k for k,p in positive)
    def pauli(q,k):
        return (x[q] if k&1 else 0)^(z[q] if k&2 else 0)
    for op in reversed(list(flat)):
        name=op.name;ts=op.targets_copy()
        ids=[t.value for t in ts]
        ps=[Fraction.from_float(p) for p in op.gate_args_copy()]
        if name=="M":
            for q in reversed(ids):
                pos-=1;x[q]^=defs[pos];z[q]=0
        elif name=="R":
            for q in ids:x[q]=z[q]=0
        elif name=="H":
            for q in reversed(ids):x[q],z[q]=z[q],x[q]
        elif name in {"S","S_DAG"}:
            for q in reversed(ids):x[q]^=z[q]
        elif name in {"SQRT_X","SQRT_X_DAG"}:
            for q in reversed(ids):z[q]^=x[q]
        elif name=="CX":
            for a,b in reversed(list(zip(ids[::2],ids[1::2]))):
                x[a]^=x[b];z[b]^=z[a]
        elif name in {"X","Y","Z","I","TICK","DETECTOR","OBSERVABLE_INCLUDE","QUBIT_COORDS"}:pass
        elif name in {"X_ERROR","Y_ERROR","Z_ERROR"}:
            k={"X_ERROR":1,"Y_ERROR":3,"Z_ERROR":2}[name]
            for q in ids:add([(pauli(q,k),ps[0])])
        elif name in {"DEPOLARIZE1","PAULI_CHANNEL_1"}:
            # Stim order X,Y,Z (mask 1,3,2).
            pp=ps if name=="PAULI_CHANNEL_1" else [ps[0]/3]*3
            for q in ids:add([(pauli(q,k),v) for k,v in zip((1,3,2),pp)])
        elif name in {"DEPOLARIZE2","PAULI_CHANNEL_2"}:
            pairs=[(k,j) for k in (0,1,3,2) for j in (0,1,3,2) if k or j] if name=="PAULI_CHANNEL_2" else [(k,j) for k in range(4) for j in range(4) if k or j]
            pp=ps if name=="PAULI_CHANNEL_2" else [ps[0]/15]*15
            for a,b in zip(ids[::2],ids[1::2]):
                add([(pauli(a,k)^pauli(b,j),v) for (k,j),v in zip(pairs,pp)])
        elif name=="E":
            k=0
            for t in ts:k^=pauli(t.value,1 if t.is_x_target else 2 if t.is_z_target else 3)
            add([(k,ps[0])])
        else:raise ValueError("unhandled fault propagation instruction "+name)
    require(pos==0,"measurement walk")
    # Independent support check (probabilities not taken from approximate DEM).
    actual=set()
    for op in flat.detector_error_model(decompose_errors=False,approximate_disjoint_errors=True).flattened():
        if op.type!="error":continue
        k=0
        for t in op.targets_copy():
            if t.is_relative_detector_id():k^=1<<t.val
            elif t.is_logical_observable_id():k^=1<<(n+t.val)
        if k:actual.add(k)
    require(actual==set(counter)-{0},"independent DEM signature support mismatch")
    return locations,counter,n,obs


def decode_safely(m,data,obs,correlated=False):
    if m is None:return np.zeros((len(data),obs),dtype=np.uint8)
    try:
        v=m.decode_batch(data,enable_correlations=correlated)
        if v.shape!=(len(data),obs):raise ValueError("decoder observable shape")
        return v
    except (ValueError,RuntimeError):
        out=np.zeros((len(data),obs),dtype=np.uint8)
        for i,row in enumerate(data):
            try:
                v=m.decode(row,enable_correlations=correlated)
                if v.shape==(obs,):out[i]=v
            except (ValueError,RuntimeError):pass
        return out


def matching(c):
    try:
        dem=c.detector_error_model(decompose_errors=True,approximate_disjoint_errors=True,ignore_decomposition_failures=True)
        return pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    except (ValueError,RuntimeError):return None


def table(locations,n,obs):
    groups=defaultdict(lambda:defaultdict(Fraction))
    mask=(1<<n)-1
    for loc in locations:
        for k,p in loc:groups[k&mask][k>>n]+=p
    # Zero-fault syndrome must map to zero. On other signatures choose
    # maximum aggregate single-fault mass; tie break deterministically.
    t={s:min(row,key=lambda label:(-row[label],label)) for s,row in groups.items()}
    t[0]=0
    ambiguity=sum(len(set(row)|({0} if s==0 else set()))>1 for s,row in groups.items())
    return t,ambiguity,groups


def masks(data):
    return [int.from_bytes(row.tobytes(),"little") for row in np.packbits(data,axis=1,bitorder="little")]


def apply_lookup(pred,det,tab,obs):
    out=pred.copy()
    for i,k in enumerate(masks(det)):
        v=tab.get(k)
        if v is not None:out[i]=[(v>>j)&1 for j in range(obs)]
    return out


def certificate(c):
    locations,census,n,obs=signatures(c)
    tab,amb,groups=table(locations,n,obs)
    grouped=defaultdict(lambda:[0,Fraction()])
    mask=(1<<n)-1
    bad_alts=0;bad_locations=0
    for loc in locations:
        p=sum(v for _,v in loc)
        bad=sum((v for k,v in loc if tab[k&mask]!=(k>>n)),Fraction())
        bad_alts+=sum(tab[k&mask]!=(k>>n) for k,v in loc)
        bad_locations+=bool(bad)
        grouped[p][0]+=1;grouped[p][1]+=bad
    rows=[dict(p=str(p),count=n,bad_mass=str(b)) for p,(n,b) in sorted(grouped.items())]
    total=sum(p*n for p,(n,b) in grouped.items());bad=sum(b for n,b in grouped.values())
    sq=sum(p*p*n for p,(n,b) in grouped.items())
    pairs=(total*total-sq)/2
    claim=dict(locations=len(locations),total_probability=str(total),bad_single_mass=str(bad),
               pair_union=str(pairs),upper=str(min(Fraction(1),bad+pairs)))
    verify(rows,claim)
    scaled=[dict(scale=str(s),upper=str(min(Fraction(1),s*bad+s*s*pairs))) for s in (Fraction(1,100),Fraction(1,1000))]
    receipt=dict(scope="Exact independent-location single faults and pair union for a fixed lookup decoder; physical assumptions only",
                 detectors=n,observables=obs,alternatives=sum(census.values()),distinct_signatures=len(census),
                 support_matches_dem=True,ambiguous_syndromes=amb,bad_alternatives=bad_alts,bad_locations=bad_locations,
                 groups=rows,claim=claim,scaled_scenarios=scaled,
                 signature_sha256=hashlib.sha256(json.dumps(sorted(census.items())).encode()).hexdigest())
    return receipt,tab
