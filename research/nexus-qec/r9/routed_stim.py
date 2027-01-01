"""Fast Clifford simulation of routed snapshot QPY.

Active calibrated gate average infidelity is converted to a Pauli channel.
Readout is symmetrized to mean bit-flip probability in this path only;
the separate Aer run retains asymmetry. Idle-only relaxation is twirled.
"""
from __future__ import annotations
import argparse,math,json
from pathlib import Path
import numpy as np
import stim
from qiskit import qpy
from hardware import decoder,native,require,thermal_pauli,upper95
from snapshot import GATES,QUBITS,build_target,check_target,timed_idle
from export import BIN,digest


def convert(qc,src):
    check_target(qc,build_target())
    c=stim.Circuit()
    avail=[0.]*qc.num_qubits; activated=set(); record={}
    for op in qc.data:
        name=op.operation.name
        ids=[qc.find_bit(q).index for q in op.qubits]
        start=max((avail[i] for i in ids),default=0.)
        for i in ids:
            gap=start-avail[i]
            if gap>1e-8 and i in activated:
                q=QUBITS[i];t1=q["T1"]*1000
                t2=min(q["T2"]*1000,2*t1)
                c.append("PAULI_CHANNEL_1",[i],thermal_pauli(gap,t1,t2))
        if name=="barrier":
            duration=0.;c.append("TICK")
        elif name=="measure":
            q=QUBITS[ids[0]]
            p=(q["prob_meas1_prep0"]+q["prob_meas0_prep1"])/2
            c.append("X_ERROR",ids,p)
            bit=qc.find_bit(op.clbits[0]).index
            require(bit not in record,"classical bit reused")
            record[bit]=c.num_measurements
            c.append("M",ids)
            duration=q["readout_length"]
        else:
            g=GATES[name,tuple(ids)]
            duration=g["gate_length"]
            if name=="rz":
                angle=float(op.operation.params[0]);k=round(angle/(math.pi/2))
                require(math.isclose(angle,k*math.pi/2,abs_tol=1e-8),"non-Clifford routed RZ")
                if k%4:c.append({1:"S",2:"Z",3:"S_DAG"}[k%4],ids)
            elif name=="ecr":
                a,b=ids
                # Qiskit ECR definition, ignoring global phase.
                c.append("S",[a]);c.append("SQRT_X",[b]);c.append("CX",[a,b]);c.append("X",[a])
            elif name in {"id","sx","x","reset"}:
                c.append({"id":"I","sx":"SQRT_X","x":"X","reset":"R"}[name],ids)
            else:raise ValueError(name)
            r=g.get("gate_error",0.)
            if r:
                dimension=2**len(ids)
                p=r*(dimension+1)/dimension
                c.append("DEPOLARIZE1" if len(ids)==1 else "DEPOLARIZE2",ids,p)
        for i in ids:avail[i]=start+duration
        if name!="barrier":activated.update(ids)
    require(set(record)==set(range(src.num_measurements)),"routed record census")
    # Translate each original absolute measurement index to actual routed
    # recording position, then attach equivalent detector annotations at end.
    n=0
    for op in src.without_noise().flattened():
        if op.name in {"M","MX","MR","MRX"}:n+=len(op.targets_copy())
        elif op.name in {"DETECTOR","OBSERVABLE_INCLUDE"}:
            targets=[stim.target_rec(record[n+t.value]-src.num_measurements) for t in op.targets_copy()]
            c.append(op.name,targets,op.gate_args_copy())
    require(n==src.num_measurements and c.num_measurements==src.num_measurements
            and c.num_detectors==src.num_detectors and c.num_observables==src.num_observables,
            "routed detector/observable identity")
    c.without_noise().detector_error_model()
    _,timing=timed_idle(qc,False)
    require(abs(max(avail)-timing["asap_duration_ns"])<1e-6,"timing parity")
    return c


def run(b,d,shots):
    src=native(b,d)
    f=BIN/f"sherbrooke-{b}{d}.qpy"
    with f.open("rb") as h:qc,=qpy.load(h)
    c=convert(qc,src)
    ref=decoder(src)
    # A matched graph decoder is an optional additional candidate; if the
    # complete routed model cannot decompose, record unsupported (not zero).
    try:matched=decoder(c,True);problem=None
    except (ValueError,RuntimeError) as e:
        matched=None;problem=str(e).splitlines()[0][:240]
    sampler=c.compile_detector_sampler(seed=20271201+d*10+(b=="z"))
    fails=mfails=0
    for start in range(0,shots,4096):
        det,obs=sampler.sample(min(shots-start,4096),separate_observables=True)
        fails+=int(np.count_nonzero(np.any(ref.decode_batch(det)!=obs,axis=1)))
        if matched is not None:
            mfails+=int(np.count_nonzero(np.any(matched.decode_batch(det,enable_correlations=True)!=obs,axis=1)))
    row=dict(basis=b,distance=d,shots=shots,qpy_sha256=digest(f),reference_failures=fails,
             reference_rate=fails/shots,reference_upper95=upper95(fails,shots),
             matched_decoder_supported=matched is not None,
             matched_failures=mfails if matched is not None else None,
             matched_rate=mfails/shots if matched is not None else None,
             matched_upper95=upper95(mfails,shots) if matched is not None else None,
             matched_error=problem)
    return row


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--shots",type=int,default=32768)
    p.add_argument("--distances",type=int,nargs="+",default=[3])
    a=p.parse_args()
    require(0<a.shots<=100000,"shot budget")
    rows=[]
    for d in a.distances:
        for b in "xz":
            r=run(b,d,a.shots);rows.append(r);print(r,flush=True)
            a.out.write_text(json.dumps(dict(scope="Offline historical snapshot, routed circuit, symmetric readout approximation; real quantum hardware not accessed.",rows=rows),indent=2)+"\n")
