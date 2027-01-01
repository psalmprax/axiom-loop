"""Model a historical 127-qubit superconducting calibration snapshot offline.

No service login or job submission. Routed circuits are native-gate QPY
binaries for the historical target. Current device validation is still required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import math
from statistics import median
from collections import defaultdict,deque

import numpy as np
from qiskit import QuantumCircuit,qpy,transpile
from qiskit.circuit import Measure,Reset,Parameter
from qiskit.circuit.library import ECRGate,IGate,RZGate,SXGate,XGate
from qiskit.transpiler import Target,InstructionProperties,QubitProperties
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel,ReadoutError,depolarizing_error,pauli_error
from hardware import HERE,decoder,native,require,thermal_pauli,upper95
from export import BIN,digest,write_qpy

PROFILE=HERE/"profiles/sherbrooke-2025-02-26.json"
DATA=json.loads(PROFILE.read_text())
NUM=len(DATA["qubits"])
QUBITS={q["i"]:q for q in DATA["qubits"]}
GATES={(g["gate"],tuple(g["q"])):g for g in DATA["gates"]}
EXCLUDED_QUBITS={i for i,q in QUBITS.items() if not (0<=q["prob_meas1_prep0"]<.5 and 0<=q["prob_meas0_prep1"]<.5)}

def available(name,ids,g):
    return not EXCLUDED_QUBITS.intersection(ids) and 0<=g.get("gate_error",0)<1-1/2**len(ids)

GATE_CLASSES={"id":IGate(),"rz":RZGate(Parameter("a")),"sx":SXGate(),"x":XGate(),"ecr":ECRGate(),"reset":Reset(),"measure":Measure()}


def build_target():
    require(NUM==127 and set(QUBITS)==set(range(NUM)),"snapshot qubit census")
    t=Target(num_qubits=NUM,qubit_properties=[QubitProperties(t1=q["T1"]*1e-6,t2=q["T2"]*1e-6) for q in DATA["qubits"]])
    for name,gate in GATE_CLASSES.items():
        props={}
        if name=="measure":
            for i,q in QUBITS.items():
                if i in EXCLUDED_QUBITS:continue
                props[(i,)]=InstructionProperties(duration=q["readout_length"]*1e-9,error=q["readout_error"])
        else:
            for (g,ids),v in GATES.items():
                if g==name and available(g,ids,v):
                    props[ids]=InstructionProperties(duration=v["gate_length"]*1e-9,error=v.get("gate_error"))
        require(bool(props),"missing native gate")
        t.add_instruction(gate,props)
    return t


def build_noise():
    """Active calibrated gate error as effective depolarization, no double
    counting T1/T2 during gates. Asymmetric measured readout error. Reset
    error unreported, left ideal. Idle-only twirled relaxation added separately.
    """
    model=NoiseModel()
    for (name,ids),g in GATES.items():
        if name=="reset" or g.get("gate_error",0)==0 or not available(name,ids,g):
            continue
        r=g["gate_error"]
        dim=2**len(ids)
        require(0<=r<1-1/dim,"gate infidelity domain")
        # Aer depolarizing lambda corresponds to average infidelity
        # r=(dim-1)/dim * lambda, not directly the Pauli probability.
        model.add_quantum_error(depolarizing_error(r*dim/(dim-1),len(ids)),name,list(ids))
    for i,q in QUBITS.items():
        if i in EXCLUDED_QUBITS:continue
        a,b=q["prob_meas1_prep0"],q["prob_meas0_prep1"]
        require(0<=a<.5 and 0<=b<.5,"readout domain")
        model.add_readout_error(ReadoutError([[1-a,a],[b,1-b]]),[i])
    return model


def timed_idle(qc,add_noise):
    """Dependency-based ASAP with barriers; historical operation durations.
    Thermal noise only during idle gaps after a wire's first activation.
    No extra active-gate relaxation; no leakage, coherent or pulse model.
    """
    avail=[0.]*qc.num_qubits
    activated=set()
    out=QuantumCircuit(qc.num_qubits,qc.num_clbits)
    idle_ns=0.;gaps=0
    for op in qc.data:
        name=op.operation.name
        ids=[qc.find_bit(q).index for q in op.qubits]
        cs=[qc.find_bit(c).index for c in op.clbits]
        start=max((avail[i] for i in ids),default=0.)
        for i in ids:
            gap=start-avail[i]
            if gap>1e-8 and i in activated:
                idle_ns+=gap;gaps+=1
                if add_noise:
                    q=QUBITS[i]
                    t1=q["T1"]*1000
                    # Snapshot can contain T2 estimates over the physical limit.
                    t2=min(q["T2"]*1000,2*t1)
                    px,py,pz=thermal_pauli(gap,t1,t2)
                    out.append(pauli_error([("I",1-px-py-pz),("X",px),("Y",py),("Z",pz)]).to_instruction(),[i])
        out.append(op.operation,ids,cs)
        if name=="barrier":duration=0.
        elif name=="measure":duration=QUBITS[ids[0]]["readout_length"]
        else:duration=GATES[name,tuple(ids)]["gate_length"]
        require(math.isfinite(duration) and duration>=0,"gate duration")
        for i in ids:avail[i]=start+duration
        if name!="barrier":activated.update(ids)
    return out,dict(asap_duration_ns=max(avail),idle_active_wire_ns=idle_ns,idle_gaps=gaps,used_qubits=len(activated))


def check_target(qc,target):
    for op in qc.data:
        name=op.operation.name
        if name!="barrier":
            require(target.instruction_supported(operation_name=name,
                    qargs=tuple(qc.find_bit(q).index for q in op.qubits)), "unsupported native gate")
    return True


def audit_counts(src, counts, matching=None):
    """Preserve raw readout order, use independent Stim detector conversion."""
    strings=list(counts)
    weights=np.asarray([counts[k] for k in strings],dtype=np.int64)
    require(all(len(s)==src.num_measurements and set(s)<=set("01") for s in strings)
            and all(weights>0),"malformed raw outcomes")
    raw=np.array([[ch=="1" for ch in reversed(s)] for s in strings],dtype=bool)
    det,obs=src.compile_m2d_converter().convert(measurements=raw,separate_observables=True)
    total=int(weights.sum())
    ans=dict(shots=total,raw_syndrome_shots=int(weights[np.any(det,axis=1)].sum()),
             raw_observable_flips=int(weights[np.any(obs,axis=1)].sum()))
    if matching is not None:
        pred=matching.decode_batch(det)
        fail=int(weights[np.any(pred!=obs,axis=1)].sum())
        ans.update(decoded_failures=fail,decoded_rate=fail/total,decoded_95_upper=upper95(fail,total))
    return ans


def connected_layout(n):
    # Deterministic breadth-first patch on the largest admitted component;
    # rank candidate roots by summed shortest distance to the chosen n sites.
    adj=defaultdict(set)
    for (g,ids),v in GATES.items():
        if g=="ecr" and available(g,ids,v):
            a,b=ids;adj[a].add(b);adj[b].add(a)
    candidates=[]
    for root in sorted(adj):
        seen={root};q=deque([(root,0)]);order=[];total=0
        while q and len(order)<n:
            x,d=q.popleft();order.append(x);total+=d
            for y in sorted(adj[x]-seen):
                seen.add(y);q.append((y,d+1))
        if len(order)==n:candidates.append((total,root,order))
    require(bool(candidates),"no connected patch of requested width")
    return min(candidates)[2]


def run(d,b,shots,target,noise,seed):
    src=native(b,d)
    with (BIN/f"{b}{d}.qpy").open("rb") as f:qc,=qpy.load(f)
    require(qc.num_qubits==2*d*d-1 and qc.num_clbits==src.num_measurements,"source binary shape")
    # Automatic layout works for d3; bound larger-width placement by
    # constructing a connected initial layout and a deterministic router.
    kwargs={} if d==3 else dict(initial_layout=connected_layout(qc.num_qubits),routing_method="basic")
    routed=transpile(qc,target=target,optimization_level=1,seed_transpiler=19,**kwargs)
    require(routed.num_clbits==qc.num_clbits and routed.count_ops().get("measure")==qc.num_clbits,
            "routed measurement census")
    check_target(routed,target)
    path=BIN/f"sherbrooke-{b}{d}.qpy"
    sha=write_qpy(routed,path)
    # All measured detector and observable correlations should be zero ideally.
    sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    ideal=audit_counts(src,sim.run(routed,shots=256 if d==3 else 32,seed_simulator=seed).result().get_counts())
    require(ideal["raw_syndrome_shots"]==0 and ideal["raw_observable_flips"]==0,"ideal routed circuit mismatch")
    idle,resources=timed_idle(routed,True)
    result=dict(basis=b,distance=d,source_qubits=qc.num_qubits,target_qubits=NUM,native_gate_counts=dict(routed.count_ops()),
                depth=routed.depth(),file_sha256=sha,ideal=ideal,resources=resources,
                routing_policy="automatic" if d==3 else "connected BFS + basic routing")
    if shots:
        noisy=AerSimulator(method="stabilizer",noise_model=noise,max_parallel_threads=1)
        # Decoder deliberately retains R8 reference weights; historical device
        # noise differs, so this is not a hardware-optimized decoding claim.
        m=decoder(src)
        counts=noisy.run(idle,shots=shots,seed_simulator=seed+1).result().get_counts()
        result["snapshot_noisy"]=audit_counts(src,counts,m)
    return result


def metadata():
    return dict(backend=DATA["backend"],calibration_date=DATA["calibration_date"],source=DATA["source"],
                source_blob_sha=DATA["blob_sha"],normalized_sha256=digest(PROFILE),qubits=NUM,
                directed_ecr_links=sum(1 for g,_ in GATES if g=="ecr"),
                admitted_ecr_links=sum(1 for (g,ids),v in GATES.items() if g=="ecr" and available(g,ids,v)),
                excluded_readout_qubits=sorted(EXCLUDED_QUBITS),
                median_T1_us=median(q["T1"] for q in QUBITS.values()),
                median_T2_us=median(q["T2"] for q in QUBITS.values()),
                median_readout_error=median(q["readout_error"] for q in QUBITS.values()),
                median_ecr_error=median(g["gate_error"] for (k,_),g in GATES.items() if k=="ecr"),
                median_ecr_ns=median(g["gate_length"] for (k,_),g in GATES.items() if k=="ecr"),
                median_readout_ns=median(q["readout_length"] for q in QUBITS.values()))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--shots",type=int,default=2048)
    p.add_argument("--distances",type=int,nargs="+",default=[3])
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    require(0<=a.shots<=100000,"shot budget")
    t=build_target();noise=build_noise();rows=[]
    for d in a.distances:
        for j,b in enumerate("xz"):
            r=run(d,b,a.shots if d<=5 else 0,t,noise,20270101+d*10+j)
            rows.append(r);print(b,d,r["native_gate_counts"].get("ecr"),r.get("snapshot_noisy"),flush=True)
            a.out.write_text(json.dumps(dict(scope="Offline historical snapshot, not current live QPU; effective active gate errors, asymmetric readout, twirled idle relaxation; ideal reset error; reference decoder.",
                                              metadata=metadata(),rows=rows),indent=2)+"\n")
