"""Actual Clifford routing onto an alternative square mesh connectivity model."""
import argparse,json,hashlib
from pathlib import Path
from collections import defaultdict
import stim,numpy as np
from code_design import scheduled,trial
from topology import bridge,verify_bridge
from export import qiskit_circuit
from topology import interactions
from scientia_x.hardware_layout_search import search,score
from apedp_dyn.nexus_qec_r10_hardware import verify_bridge as check_bridge
from hardware import physical,PROFILES
from async_trial import BIN

def mesh_path(a,b,side):
    p=[a];x,y=divmod(a,side);u,v=divmod(b,side)
    while x!=u:x+=1 if x<u else -1;p.append(x*side+y)
    while y!=v:y+=1 if y<v else -1;p.append(x*side+y)
    return p

def route(src,side,seed=3118,budget=16000):
    qc,_=qiskit_circuit(src);e=interactions(qc);size=side**2
    costs=np.zeros((size,size),dtype=np.int64)
    for a in range(size):
        for b in range(size):
            if a!=b:costs[a,b]=len(bridge(mesh_path(a,b,side)))
    cfg=search(e,costs,range(size),qc.num_qubits,seed,budget)
    mapping=cfg["mapping"];paths={}
    touched=set(mapping)
    for a,b,w in e:
        for x,y in ((a,b),(b,a)):
            p=mesh_path(mapping[x],mapping[y],side);ops=bridge(p);check_bridge(p,ops);paths[x,y]=p;touched.update(p)
    out=stim.Circuit()
    for i in sorted(touched):out.append("QUBIT_COORDS",[i],list(divmod(i,side)))
    extras=sorted(touched-set(mapping))
    if extras:out.append("R",extras);out.append("TICK")
    for op in src.flattened():
        if op.name=="QUBIT_COORDS":continue
        if op.name=="CX":
            ids=[x.value for x in op.targets_copy()]
            pending=[paths[a,b]for a,b in zip(ids[::2],ids[1::2])]
            while pending:
                used=set();remaining=[];batch=[]
                for p in pending:
                    if set(p)&used:remaining.append(p)
                    else:used.update(p);batch.append(bridge(p))
                for i in range(max(map(len,batch))):
                    ops=[e for b in batch if i<len(b) for e in [b[i]]]
                    out.append("CX",[x for e in ops for x in e]);out.append("TICK")
                pending=remaining
        elif op.name in ("DETECTOR","OBSERVABLE_INCLUDE","TICK"):out.append(op)
        else:out.append(op.name,[mapping[t.value]for t in op.targets_copy()],op.gate_args_copy())
    out.detector_error_model()
    if out.num_measurements!=src.num_measurements or out.num_detectors!=src.num_detectors or out.num_observables!=src.num_observables:raise ValueError("record contract")
    cx=sum(len(i.targets_copy())//2 for i in out if i.name=="CX")
    if cx!=score(mapping,e,costs):raise ValueError("route count")
    return out,dict(side=side,physical_sites=len(touched),cx=cx,mapping=mapping,budget=budget)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--codes",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--shots",type=int,default=2048);a=p.parse_args()
    rows=[]
    for r in json.loads(a.codes.read_text())["training"]:
        if r["code"] not in ("rotated","systematic-9"):continue
        s=scheduled(r["geometry"],r["basis"],r["schedule"]["layers"])
        c,info=route(s,5)
        file=BIN/f"mesh-{r['code']}-{r['basis']}.stim";file.write_text(str(c)+"\n")
        noisy,res=physical(c,PROFILES[1]);v=dict(code=r["code"],basis=r["basis"],mapping=info,resource=res,
                                      file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                                      rows=trial(noisy,a.shots,311855+(r["basis"]=="z")))
        rows.append(v);print(v,flush=True)
    a.out.write_text(json.dumps(dict(scope="counterfactual square mesh native nearest-neighbor CX with independent bridge and record checks; nominal analytic profile and correlated stress; not a device",rows=rows),indent=2)+"\n")
