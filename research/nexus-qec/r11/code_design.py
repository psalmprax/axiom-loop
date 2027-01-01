"""Joint new CSS, exact extraction ordering, physical routing and parity-checked decoding."""
import sys,json,argparse,hashlib,time,math
from pathlib import Path
import numpy as np
import stim
from qiskit import qpy
from qiskit_aer import AerSimulator
from async_trial import HERE,ROOT,BIN,profile,relax
from topology import propose,lower,interactions,bridge,verify_bridge
from topology import rotated_geometry,code_memory
from campaign import read_binary,ideal_grid
from hardware import physical,native,upper95,Profile
from snapshot import audit_counts,timed_idle
from export import qiskit_circuit
from routed_stim import convert
from axiom_gtc.sparse_geometry_qec import css_from_rows
from scientia_x.hardware_extraction import discover,net
from apedp_dyn.nexus_hardware_r11 import verify_schedule
from apedp_dyn.nexus_qec_r10_hardware import verify_css
from ldpc import BpOsdDecoder
from scipy.sparse import csr_matrix

def edges(code):
    n=code["n"];return [(n+i,q) if b=="x" else (q,n+i) for i,(b,r) in enumerate([("x",r) for r in code["sx"]]+[("z",r) for r in code["sz"]]) for q in range(n)if r>>q&1]

def scheduled(code,basis,layers,rounds=3):
    n=code["n"];checks=[("x",r) for r in code["sx"]]+[("z",r)for r in code["sz"]]
    total=n+len(checks)
    s=css_from_rows(n,code["sx"],code["sz"]);logical=(s.lx if basis=="x" else s.lz)[0]
    c=stim.Circuit()
    for q in range(total):c.append("QUBIT_COORDS",[q],[2*q,0])
    c.append("RX" if basis=="x" else "R",list(range(n)))
    for i,(b,r) in enumerate(checks):c.append("RX"if b=="x"else "R",[n+i])
    c.append("TICK");prev={}
    for _ in range(rounds):
        for layer in layers:
            c.append("CX",[q for e in layer for q in e]);c.append("TICK")
        curr={}
        for i,(b,r) in enumerate(checks):
            curr[i]=c.num_measurements;c.append("MRX"if b=="x"else "MR",[n+i])
        for i,(b,r) in enumerate(checks):
            if i in prev or b==basis:
                ids=[curr[i]]+([prev[i]]if i in prev else [])
                c.append("DETECTOR",[stim.target_rec(k-c.num_measurements)for k in ids])
        prev=curr;c.append("TICK")
    offset=c.num_measurements;c.append("MX"if basis=="x"else "M",list(range(n)))
    for i,(b,r)in enumerate(checks):
        if b==basis:c.append("DETECTOR",[stim.target_rec(prev[i]-c.num_measurements)]+[stim.target_rec(offset+j-c.num_measurements)for j in range(n)if r>>j&1])
    c.append("OBSERVABLE_INCLUDE",[stim.target_rec(offset+j-c.num_measurements)for j in range(n)if logical>>j&1],[0])
    c.detector_error_model()
    return c

def decoder(c):
    dem=c.detector_error_model(approximate_disjoint_errors=True).flattened()
    ops=[i for i in dem if i.type=="error"];h=np.zeros((dem.num_detectors,len(ops)),dtype=np.uint8)
    o=np.zeros((dem.num_observables,len(ops)),dtype=np.uint8);p=[]
    for j,i in enumerate(ops):
        p.append(i.args_copy()[0])
        for t in i.targets_copy():
            if t.is_relative_detector_id():h[t.val,j]^=1
            if t.is_logical_observable_id():o[t.val,j]^=1
    bp=BpOsdDecoder(csr_matrix(h),channel_probs=p,max_iterations=20)
    return h,o,bp

def trial(c,shots,seed,labels=("nominal","correlated")):
    h,o,bp=decoder(c);rows=[]
    for j,label in enumerate(labels):
        ds,y=profile(c,label).compile_detector_sampler(seed=seed+j*101).sample(shots,separate_observables=True)
        invalid=f=0
        for s,v in zip(ds,y):
            x=bp.decode(s.astype(np.uint8))
            if not np.array_equal(h@x%2,s):invalid+=1;f+=1
            else:f+=int(np.any(o@x%2!=v))
        rows.append(dict(profile=label,shots=shots,seed=seed+j*101,failures=f,invalid_syndromes=invalid,upper95=upper95(f,shots)))
    return rows

def training(geometry,shots=512):
    codes=[dict(id="rotated",**rotated_geometry())]
    for n in (7,9,11,13):
        r=min([r for p in geometry["panels"].values()for r in p["frontier"]if r["n"]==n],key=lambda r:(r["edges"],r["degree"],r["rank"]))
        codes.append(dict(id=f"systematic-{n}",**r))
    rows=[];sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    for code in codes:
        n=code["n"];total=n+len(code["sx"])+len(code["sz"])
        verify_css(n,code["sx"],code["sz"],code["k"],code["dx"],code["dz"])
        e=edges(code);s=discover(total,e,4096,3110+n)
        verify_schedule(total,e,s["layers"])
        # Preserve known efficient native extraction as a baseline for rotated patches.
        cfg=propose(scheduled(code,"x",s["layers"]),budget=8000,seeds=(19,719))
        selected=min(cfg["chosen"],key=lambda x:(x["calibrated_cost"],x["actual_cx_count"]))
        for b in "xz":
            src=scheduled(code,b,s["layers"])
            qc,res=lower(src,selected["mapping"]);qc=relax(qc,"all");_,res=timed_idle(qc,False)
            val=audit_counts(src,sim.run(qc,shots=32,seed_simulator=12331).result().get_counts())
            if val["raw_observable_flips"] or val["raw_syndrome_shots"]:raise ValueError("ideal routed mismatch")
            c=convert(qc,src);direct,rr=physical(src,ideal_grid())
            # Direct graph and historical ECR backend are distinct contracts.
            h=trial(c,shots,320311+(b=="z"))
            d=trial(direct,shots,320311+(b=="z"))
            path=BIN/f"{code['id']}-{b}.qpy"
            with path.open("wb")as f:qpy.dump(qc,f)
            row=dict(code=code["id"],basis=b,n=n,schedule=s,geometry=code,mapping=selected["mapping"],
                     native_resource=dict(ecr=int(qc.count_ops()["ecr"]),qubits=res["used_qubits"],duration_ns=res["asap_duration_ns"]),direct_resource=rr,
                     search_budget=cfg["total_proposal_budget"],native=h,direct=d,ideal=val,binary=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            print(code["id"],b,"depth",s["depth"],"native",row["native_resource"],[x["failures"] for x in h],"direct",[x["failures"]for x in d],flush=True);rows.append(row)
    return rows

def holdout(rows,shots=4096):
    groups={}
    for r in rows:groups.setdefault(r["code"],[]).append(r)
    # Freeze top new candidate for each model, plus the same-generator rotated baseline.
    winners={"rotated"}
    for mode in ("native","direct"):
        choices=sorted(groups,key=lambda g:(sum(x["failures"]for r in groups[g]for x in r[mode]),g))
        winners.add(next(x for x in choices if x!="rotated"))
    out=[]
    for r in rows:
        if r["code"] not in winners:continue
        b=r["basis"];src=scheduled(r["geometry"],b,r["schedule"]["layers"])
        qc=read_binary(BIN/r["binary"]);c=convert(qc,src);d,_=physical(src,ideal_grid())
        v=dict(code=r["code"],basis=b,native=trial(c,shots,321119+(b=="z")),direct=trial(d,shots,321119+(b=="z")))
        out.append(v);print("holdout",v,flush=True)
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--geometry",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--train",type=int,default=512);p.add_argument("--holdout",type=int,default=2048);a=p.parse_args()
    rows=training(json.loads(a.geometry.read_text()),a.train)
    a.out.write_text(json.dumps(dict(training=rows),indent=2)+"\n")
    h=holdout(rows,a.holdout)
    a.out.write_text(json.dumps(dict(scope="bounded systematic CSS portfolio, independently exact extraction map, actual native routed model and separate counterfactual direct model; BP-OSD approximate DEM with all syndrome violations counted failures",training=rows,holdout=h),indent=2)+"\n")
