"""Exact gate-stream-preserving barrier relaxation, historical noise plus stress."""
import sys,json,hashlib,math,argparse
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit,qpy
from qiskit_aer import AerSimulator
import stim
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r10"))
from topology import ROOT as RROOT,compact_single_qubit,require
from campaign import read_binary,scaled
from topology import BIN as R10BIN
from snapshot import timed_idle,audit_counts,check_target,build_target
from hardware import native,decoder,upper95
from routed_stim import convert
from faults import signatures,masks
from axiom_gtc.hardware_posterior import posterior

HERE=Path(__file__).resolve().parent;BIN=HERE/"binaries"

def source_path(a,b):
    return ROOT/"r9/binaries"/f"sherbrooke-{b}3.qpy" if a==-1 else R10BIN/f"rotated-{b}3-p{a}.qpy"

def gate_stream(qc):
    return [(op.operation.name,tuple(map(str,op.operation.params)),
             tuple(qc.find_bit(q).index for q in op.qubits),tuple(qc.find_bit(c).index for c in op.clbits))
            for op in qc.data if op.operation.name!="barrier"]

def relax(qc,policy):
    if policy not in ("all","round","half","original"):raise ValueError("barrier policy")
    out=QuantumCircuit(qc.num_qubits,qc.num_clbits);previous=set();i=0
    for op in qc.data:
        name=op.operation.name
        if name=="barrier":
            i+=1
            keep=policy=="original" or (policy=="round" and bool(previous&{"measure","reset"})) or (policy=="half" and i%2==0)
            previous=set()
            if not keep:continue
        else:previous.add(name)
        out.append(op.operation,[qc.find_bit(q).index for q in op.qubits],[qc.find_bit(c).index for c in op.clbits])
    out.metadata=qc.metadata
    require(gate_stream(qc)==gate_stream(out),"nonbarrier gate stream changed")
    check_target(out,build_target())
    return out

def correlated(c,p=.001):
    """Separate stated circuit-level correlated ZZ alternative after each CX.
    Not a fitted crosstalk channel or a physical continuous-time model.
    """
    if not 0<=p<=.1:raise ValueError("correlated stress")
    out=stim.Circuit()
    for op in c:
        out.append(op)
        if op.name=="CX":
            ids=[t.value for t in op.targets_copy()]
            for a,b in zip(ids[::2],ids[1::2]):out.append("E",[stim.target_z(a),stim.target_z(b)],p)
    return out

def profile(c,label):
    if label=="nominal":return c
    if label=="drift":return scaled(c,1.25)
    if label=="correlated":return correlated(scaled(c,1.25))
    raise ValueError("profile")

def one(a,b,pol,shots=2048,seed=310110):
    src=native(b,3);q0=read_binary(source_path(a,b));qc=relax(q0,pol)
    c=convert(qc,src);ref=decoder(src);_,res=timed_idle(qc,False)
    rows=[]
    for i,label in enumerate(("nominal","drift","correlated")):
        d,y=profile(c,label).compile_detector_sampler(seed=seed+100*i+(b=="z")).sample(shots,separate_observables=True)
        p=ref.decode_batch(d);f=int(np.any(p!=y,axis=1).sum())
        rows.append(dict(profile=label,shots=shots,failures=f,seed=seed+100*i+(b=="z"),upper95=upper95(f,shots)))
    return dict(architecture=a,basis=b,policy=pol,resources=dict(ecr=int(qc.count_ops()["ecr"]),qubits=res["used_qubits"],duration_ns=res["asap_duration_ns"]),rows=rows)

def training(shots=4096):
    rows=[]
    for a in (-1,0,1):
        for pol in ("original","half","round","all"):
            for b in "xz":
                r=one(a,b,pol,shots)
                rows.append(r);print(a,pol,b,r["resources"],[x["failures"] for x in r["rows"]],flush=True)
    return rows

def select(rows):
    groups={}
    for r in rows:groups.setdefault((r["architecture"],r["policy"]),[]).append(r)
    base=groups[-1,"original"]
    def key(rs):return (sum(z["failures"] for r in rs for z in r["rows"]),sum(r["resources"]["duration_ns"] for r in rs),rs[0]["architecture"],rs[0]["policy"])
    winners=sorted(groups.values(),key=key)
    # Pareto ranking only on training, holdout frozen later.
    candidates=[(-1,"original")]
    for rs in winners:
        cfg=(rs[0]["architecture"],rs[0]["policy"])
        if cfg not in candidates:candidates.append(cfg)
        if len(candidates)==4:break
    return candidates

def holdout(candidates,shots=16384):
    rows=[];sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    for a,policy in candidates:
        for b in "xz":
            src=native(b,3);q0=read_binary(source_path(a,b));qc=relax(q0,policy);c=convert(qc,src)
            locs,_,n,o=signatures(c)
            mat,dec,dist=posterior(locs,n,o);del mat
            ref=decoder(src);data=[]
            for j,label in enumerate(("nominal","drift","correlated")):
                seed=3111900+j*101+(b=="z")
                d,y=profile(c,label).compile_detector_sampler(seed=seed).sample(shots,separate_observables=True)
                p=ref.decode_batch(d);f=int(np.any(p!=y,axis=1).sum())
                v=dec[np.asarray(masks(d),dtype=np.int64)]
                g=int(np.sum(v!=y[:,0]))
                data.append(dict(profile=label,seed=seed,shots=shots,reference_failures=f,posterior_failures=g,posterior_upper95=upper95(g,shots)))
            _,res=timed_idle(qc,False);val=audit_counts(src,sim.run(qc,shots=64,seed_simulator=12331).result().get_counts())
            require(val["raw_syndrome_shots"]==val["raw_observable_flips"]==0,"ideal replay")
            name=f"async-a{a}-{policy}-{b}.qpy";p=BIN/name
            with p.open("wb") as file:qpy.dump(qc,file)
            row=dict(architecture=a,basis=b,policy=policy,resources=dict(ecr=int(qc.count_ops()["ecr"]),qubits=res["used_qubits"],duration_ns=res["asap_duration_ns"]),
                     qpy=name,qpy_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),distribution=dist,decision_sha256=hashlib.sha256(dec.tobytes()).hexdigest(),ideal=val,rows=data)
            rows.append(row);print("holdout",a,policy,b,row["resources"],[(x["reference_failures"],x["posterior_failures"]) for x in data],flush=True)
    return rows

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--train",type=int,default=4096);p.add_argument("--holdout",type=int,default=16384);a=p.parse_args()
    t=training(a.train);cfg=select(t)
    a.out.write_text(json.dumps(dict(training=t,candidates=cfg),indent=2)+"\n")
    h=holdout(cfg,a.holdout)
    a.out.write_text(json.dumps(dict(scope="Offline historic calibration, exact nonbarrier gate sequence, optimistic ASAP rescheduling, synthetic drift and added ZZ per CX stress; no cross-gate hardware crosstalk fit",training=t,candidates=cfg,holdout=h),indent=2)+"\n")
