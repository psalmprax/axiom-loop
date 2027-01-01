"""Offline, physically parameterized memory scheduling and decoder experiments.

All times are ns; stochastic Pauli probabilities are probabilities, not gate
infidelities. No device claim or inheritance of the R8 certificate.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import pymatching
from scipy.stats import beta
import stim

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r8"))
from compact import optimized_compact

ANNOTATIONS = {"QUBIT_COORDS", "DETECTOR", "OBSERVABLE_INCLUDE", "SHIFT_COORDS"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


@dataclass(frozen=True)
class Profile:
    name: str
    t1_ns: float
    t2_ns: float
    h_ns: int
    cx_ns: int
    measure_ns: int
    reset_ns: int
    h_p: float
    cx_p: float
    readout_p: float
    reset_p: float
    crosstalk_p: float = 0.0

    def validate(self):
        require(all(math.isfinite(x) and x > 0 for x in (self.t1_ns, self.t2_ns))
                and self.t2_ns <= 2*self.t1_ns, "invalid coherence times")
        require(all(type(x) is int and x > 0 for x in
                    (self.h_ns,self.cx_ns,self.measure_ns,self.reset_ns)), "invalid durations")
        require(all(math.isfinite(p) and 0 <= p < .25 for p in
                    (self.h_p,self.cx_p,self.readout_p,self.reset_p,self.crosstalk_p)), "invalid error probability")


PROFILES = (
    Profile("optimistic_grid",300000,250000,20,100,300,300,.0001,.001,.002,.001),
    Profile("nominal_grid",100000,80000,35,250,700,700,.0004,.004,.015,.005),
    Profile("nominal_correlated",100000,80000,35,250,700,700,.0004,.004,.015,.005,.0005),
    Profile("stress_grid",60000,45000,50,400,1000,1000,.001,.009,.025,.01,.001),
)


def thermal_pauli(t_ns, t1_ns, t2_ns):
    """Pauli twirl of zero-temperature relaxation/dephasing, Bloch diagonal."""
    require(math.isfinite(t_ns) and t_ns >= 0 and
            math.isfinite(t1_ns) and math.isfinite(t2_ns) and
            t1_ns > 0 and 0 < t2_ns <= 2*t1_ns, "thermal domain")
    x = -math.expm1(-t_ns/t1_ns)/4
    z = -math.expm1(-t_ns/t2_ns)/2 - x
    require(z >= -1e-14 and 2*x+max(z,0.) <= 1, "thermal Pauli simplex")
    return (x,x,max(z,0.))


def native(basis, distance):
    require(basis in {"x","z"} and type(distance) is int and distance >= 3 and distance % 2, "code domain")
    return optimized_compact(basis,distance)[0]


def layers(circuit):
    """Lower RX/MRX/MX to Z reset/readout and H on disjoint wires.
    Flush before any detector to preserve every rec[-k] and readout ordering.
    Each emitted tuple contains one parallel homogeneous primitive operation.
    """
    pending = []
    def flush():
        if not pending:
            return []
        names = {a.name for a in pending}
        ids = [[t.value for t in a.targets_copy()] for a in pending]
        flat = [q for group in ids for q in group]
        require(len(flat)==len(set(flat)), "overlapping original tick")
        if names == {"CX"}:
            require(len(flat)%2==0, "CX pairs")
            return [("CX",flat,[])]
        if names <= {"R","RX"}:
            xs = [q for a,qs in zip(pending,ids) if a.name=="RX" for q in qs]
            return [("R",flat,[])]+([("H",xs,[])] if xs else [])
        if names <= {"M","MX","MR","MRX"}:
            xs = [q for a,qs in zip(pending,ids) if a.name.endswith("X") for q in qs]
            reset = [q for a,qs in zip(pending,ids) if a.name.startswith("MR") for q in qs]
            rx = [q for a,qs in zip(pending,ids) if a.name=="MRX" for q in qs]
            final = [q for a,qs in zip(pending,ids) if a.name in {"M","MX"} for q in qs]
            return ([("H",xs,[])] if xs else [])+[("M",flat,final)]+(
                [("R",reset,[])]+([("H",rx,[])] if rx else []) if reset else [])
        raise ValueError("unhandled parallel native layer: "+str(names))
    for op in circuit.without_noise().flattened():
        if op.name in ANNOTATIONS or op.name=="TICK":
            yield from flush()
            pending.clear()
            if op.name!="TICK":
                yield op
        else:
            pending.append(op)
    yield from flush()


def physical(circuit, profile=None):
    """Z-basis hardware lowering with gate activity and idle decoherence.
    Reset has explicit preparation error (not double-counted relaxation).
    Measurement has thermal evolution before readout plus classical bit flip.
    Crosstalk creates ZZ on neighboring simultaneously driven disjoint CXs.
    """
    if profile is not None:
        profile.validate()
    coords = circuit.get_final_qubit_coordinates()
    active = set(coords)
    finished = set()
    by_coord = {tuple(v[:2]):q for q,v in coords.items()}
    adjacent = {(q,r) for q,v in coords.items() for dx,dy in ((1,1),(1,-1),(-1,1),(-1,-1))
                if (r:=by_coord.get((v[0]+dx,v[1]+dy))) is not None and q<r}
    output=stim.Circuit()
    counts=Counter()
    durations = {"H":profile.h_ns,"CX":profile.cx_ns,"M":profile.measure_ns,"R":profile.reset_ns} if profile else {}
    def thermal(qs,t):
        if qs and profile:
            p = thermal_pauli(t,profile.t1_ns,profile.t2_ns)
            if sum(p)>0:
                output.append("PAULI_CHANNEL_1",sorted(qs),p)
            counts["thermal_qubit_intervals"]+=len(qs)
    for layer in layers(circuit):
        if isinstance(layer,stim.CircuitInstruction):
            output.append(layer)
            continue
        op,qs,final=layer
        used=set(qs)
        require(not used & finished and used <= active,"invalid active wires")
        count=len(qs)//2 if op=="CX" else len(qs)
        counts[op]+=count
        counts["layers_"+op]+=1
        counts["idle_qubit_intervals"]+=len(active-finished-used)
        if profile:
            t=durations[op]; counts["duration_ns"]+=t
            counts["idle_qubit_ns"]+=len(active-finished-used)*t
            if op=="M":
                thermal(used,t)
                output.append("X_ERROR",qs,profile.readout_p)
        output.append(op,qs)
        if profile:
            if op=="R":
                output.append("X_ERROR",qs,profile.reset_p)
            elif op=="H":
                thermal(used,t)
                output.append("DEPOLARIZE1",qs,profile.h_p)
            elif op=="CX":
                thermal(used,t)
                output.append("DEPOLARIZE2",qs,profile.cx_p)
                if profile.crosstalk_p:
                    pairs={q:i//2 for i,q in enumerate(qs)}
                    for a,b in sorted(adjacent):
                        if a in pairs and b in pairs and pairs[a]!=pairs[b]:
                            output.append("E",[stim.target_z(a),stim.target_z(b)],profile.crosstalk_p)
                            counts["crosstalk_locations"]+=1
            thermal(active-finished-used,t)
        finished.update(final)
        output.append("TICK")
    require(output.num_measurements==circuit.num_measurements and
            output.num_detectors==circuit.num_detectors and
            output.num_observables==circuit.num_observables, "measurement contract")
    require(len(finished)>0,"missing final readout")
    return output,dict(counts)


def decoder(circuit, correlated=False):
    # Disjoint PAULI_CHANNEL_1 alternatives are approximated only for the DEM
    # decoder; the underlying Monte Carlo samples the original channels.
    dem=circuit.detector_error_model(decompose_errors=True,approximate_disjoint_errors=True)
    return pymatching.Matching.from_detector_error_model(dem,enable_correlations=correlated)


def upper95(fails,shots):
    require(type(fails) is int and type(shots) is int and 0 <= fails <= shots and shots>0,"binomial domain")
    return 1. if fails==shots else float(beta.ppf(.95,fails+1,shots-fails))


def experiment(basis,distance,profile,shots,seed):
    original=native(basis,distance)
    if profile is None:
        noisy=original
        counts={}
        name="r8_reference"
    else:
        noisy,counts=physical(original,profile)
        name=profile.name
    # Exact deterministic detector and observable check (no gauge allowance).
    noisy.without_noise().detector_error_model()
    m=decoder(noisy)
    correlated=bool(profile and profile.crosstalk_p)
    cm=decoder(noisy,True) if correlated else None
    sampler=noisy.compile_detector_sampler(seed=seed)
    fail=cfail=events=0
    for start in range(0,shots,4096):
        n=min(shots-start,4096)
        det,obs=sampler.sample(n,separate_observables=True)
        pred=m.decode_batch(det)
        fail+=int(np.count_nonzero(np.any(pred!=obs,axis=1)))
        events+=int(np.count_nonzero(np.any(det,axis=1)))
        if cm is not None:
            pred=cm.decode_batch(det,enable_correlations=True)
            cfail+=int(np.count_nonzero(np.any(pred!=obs,axis=1)))
    row=dict(basis=basis,distance=distance,model=name,physical_qubits=len(original.get_final_qubit_coordinates()),
             circuit_sha256=hashlib.sha256(str(noisy).encode()).hexdigest(),shots=shots,seed=seed,
             failures=fail,rate=fail/shots,one_sided_95_upper=upper95(fail,shots),nonzero_syndrome_shots=events,
             resources=counts)
    if cm is not None:
        row.update(correlated_decoder_failures=cfail,correlated_decoder_rate=cfail/shots,
                   correlated_decoder_95_upper=upper95(cfail,shots))
    return row


def projected_resources(distance,profile,basis):
    # Exact layer formula for this specific rotated-memory schedule:
    # reset,H; each round 4 CX,H,M,R,H; final H iff X, M.
    # This is checked against constructed small circuits; not a QPU estimate.
    init=profile.reset_ns+profile.h_ns
    cycle=4*profile.cx_ns+2*profile.h_ns+profile.measure_ns+profile.reset_ns
    end=profile.measure_ns+(profile.h_ns if basis=="x" else 0)
    return dict(distance=distance,basis=basis,profile=profile.name,physical_qubits=2*distance**2-1,
                duration_ns=init+distance*cycle+end,round_ns=cycle,
                measurements=distance*(distance**2-1)+distance**2,
                concurrent_10M_qubit_slots=(2*distance**2-1)*10**7)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--shots",type=int,default=32768)
    parser.add_argument("--distances",type=int,nargs="+",default=[3,5,7,9])
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    require(0<args.shots<=10**7,"shot budget")
    rows=[]
    for i,profile in enumerate((None,*PROFILES)):
        for d in args.distances:
            for j,b in enumerate("xz"):
                r=experiment(b,d,profile,args.shots,20270101+10000*i+d*10+j)
                if profile:
                    expect=projected_resources(d,profile,b)
                    require(expect["duration_ns"]==r["resources"]["duration_ns"],"duration formula mismatch")
                rows.append(r)
                print(r["model"],b,d,r["failures"],r.get("correlated_decoder_failures"),flush=True)
                payload=dict(scope="Offline Pauli-twirled T1/T2 grid model; sampled not certified; no calibrated QPU or leakage model.",
                             profiles=[asdict(p) for p in PROFILES],rows=rows,
                             resource_projections=[projected_resources(d,p,b) for d in (101,151,201,251) for p in PROFILES for b in "xz"])
                tmp=args.out.with_suffix(".tmp")
                tmp.write_text(json.dumps(payload,indent=2)+"\n")
                tmp.replace(args.out)


if __name__=="__main__":
    main()
