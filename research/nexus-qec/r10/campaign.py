"""Common-holdout routed hardware comparisons, finite fault certificates,
co-designed counterfactual graph, and noisy logical-CX experiment."""
from __future__ import annotations

import argparse,json,math,sys,hashlib
from pathlib import Path
from statistics import median
import numpy as np
import stim
from qiskit import qpy
from topology import HERE,ROOT,BIN,network,interactions,verify_bridge,bridge,rotated_geometry,steane,code_memory,require
from hardware import native,decoder,upper95,Profile,physical
from export import qiskit_circuit,digest
from snapshot import GATES,QUBITS,metadata,timed_idle
from routed_stim import convert
from faults import certificate,matching,decode_safely,apply_lookup
from apedp_dyn.nexus_qec_r10_hardware import verify_css,verify_bridge as independent_bridge
from nexus_hardware_physics import heat_proxy

def source(name,b,d):
    return native(b,d) if name=="rotated" else code_memory(steane(),b)

def read_binary(path):
    if path.suffix==".xz":
        import lzma,io
        return qpy.load(io.BytesIO(lzma.decompress(path.read_bytes())))[0]
    with path.open("rb") as f:return qpy.load(f)[0]

def scaled(c,scale):
    out=stim.Circuit()
    for op in c:
        if op.name in {"PAULI_CHANNEL_1","PAULI_CHANNEL_2","DEPOLARIZE1","DEPOLARIZE2","X_ERROR","Y_ERROR","Z_ERROR","E"}:
            a=[x*scale for x in op.gate_args_copy()]
            require(sum(a)<=1,"drift exits valid probability simplex")
            out.append(op.name,op.targets_copy(),a)
        else:out.append(op)
    return out

def sample(c,baseline,tab,matched,shots,seed):
    sampler=c.compile_detector_sampler(seed=seed)
    fb=fl=fm=0;obs=c.num_observables
    for start in range(0,shots,4096):
        det,o=sampler.sample(min(shots-start,4096),separate_observables=True)
        a=decode_safely(baseline,det,obs)
        fb+=int(np.count_nonzero(np.any(a!=o,axis=1)))
        if matched is not None:
            v=decode_safely(matched,det,obs,True)
            fm+=int(np.count_nonzero(np.any(v!=o,axis=1)))
        else:v=a
        if tab is not None:
            v=apply_lookup(v,det,tab,obs)
            fl+=int(np.count_nonzero(np.any(v!=o,axis=1)))
    result=dict(shots=shots,baseline_failures=fb,baseline_upper95=upper95(fb,shots))
    if matched is not None:result.update(matched_failures=fm,matched_upper95=upper95(fm,shots))
    if tab is not None:result.update(lookup_failures=fl,lookup_upper95=upper95(fl,shots))
    return result

def one_trial(name,b,d,qc,shots,seed,with_cert=True):
    src=source(name,b,d)
    c=convert(qc,src)
    tab=None;cert=None;matched=matching(c) if with_cert else None
    if with_cert:cert,tab=certificate(c)
    base=decoder(src) if name=="rotated" else matched
    results=[]
    for j,factor in enumerate((1.,1.25) if with_cert else (1.,)):
        # Frozen decoder calibrated to nominal; synthetic common drift only.
        r=sample(scaled(c,factor),base,tab,matched,shots,seed+j)
        r.update(scale=factor,seed=seed+j,matched_available=matched is not None)
        results.append(r)
    return dict(results=results,certificate=cert)

def co_design(mapping):
    src=native("x",3);qc,_=qiskit_circuit(src)
    e=interactions(qc);ids,pairs,paths,_,_=network()
    edges=[tuple(sorted((mapping[a],mapping[b]))) for a,b,w in e]
    extra=sorted(set(edges)-set(pairs))
    degree={q:sum(q in edge for edge in edges) for q in set(mapping)}
    for a,b,w in e:independent_bridge(paths[mapping[a],mapping[b]],bridge(paths[mapping[a],mapping[b]]))
    return dict(scope="Counterfactual direct couplers; fabrication, frequency collisions, crosstalk and packaging unproven",
                existing_edges=len(set(edges)&set(pairs)),additional_edges=[list(e) for e in extra],
                required_edges=len(set(edges)),required_max_degree=max(degree.values()),
                direct_cx=sum(w for _,_,w in e),qubits=len(mapping))

def ideal_grid():
    md=metadata()
    sx=median(g["gate_error"] for (k,_),g in GATES.items() if k=="sx")
    h=median(g["gate_length"] for (k,_),g in GATES.items() if k=="sx")
    reset=median(g["gate_length"] for (k,_),g in GATES.items() if k=="reset")
    # Effective per-gate calibrated errors plus twirled gate-time relaxation
    # here are deliberately a conservative synthetic profile, not a fit.
    return Profile("synthetic_direct_snapshot_medians",md["median_T1_us"]*1000,
                   min(md["median_T2_us"],2*md["median_T1_us"])*1000,
                   round(h),round(md["median_ecr_ns"]),round(md["median_readout_ns"]),round(reset),
                   sx*1.5,md["median_ecr_error"]*1.25,md["median_readout_error"],0.)

def live(shots=8192):
    sys.path.insert(0,str(ROOT/"r7"))
    import logical
    p=ideal_grid()
    rows=[]
    for word in ("0102010","2020"):
        for b in "xz":
            src=logical.circuit(word,b,True)
            c,res=physical(src,p)
            c.without_noise().detector_error_model()
            r,t=certificate(c)
            m=matching(c)
            a=sample(c,m,t,m,shots,20270113+(b=="z"))
            rows.append(dict(word=word,basis=b,qubits=len(src.get_final_qubit_coordinates()),resources=res,result=a,
                             certificate=r,scope="three logical lanes with noisy repeated extraction and remote logical CX; not universal fault tolerance"))
    return rows

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--topology",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--shots",type=int,default=16384)
    a=p.parse_args()
    topo=json.loads(a.topology.read_text());rows=[]
    for g in (topo["geometry"]["rotated"],topo["geometry"]["steane"],*topo["geometry"]["rotated_basis"]["frontier"],*topo["geometry"]["steane_basis"]["frontier"]):
        verify_css(g["n"],g["sx"],g["sz"],g["k"],g["dx"],g["dz"])
    code=co_design(next(r["placement"]["mapping"] for r in topo["rows"] if r["name"]=="rotated" and r["distance"]==3 and r["candidate"]==0))
    configs=[dict(name="rotated",distance=3,basis=b,candidate=-1,file=str(ROOT/"r9/binaries"/f"sherbrooke-{b}3.qpy")) for b in "xz"]
    configs+=topo["rows"]
    for r in configs:
        file=Path(r["file"]);file=file if file.is_absolute() else BIN/file
        qc=read_binary(file)
        d=r["distance"];b=r["basis"];name=r["name"]
        out=one_trial(name,b,d,qc,a.shots if d==3 else 4096,
                      20270111+d*10+(b=="z"),with_cert=d==3)
        _,res=timed_idle(qc,False)
        row=dict(name=name,distance=d,basis=b,candidate=r["candidate"],file=file.name,
                 sha256=digest(file),native_ecr=qc.count_ops().get("ecr"),resources=res,
                 heat_proxy=heat_proxy(res["used_qubits"],qc.count_ops().get("ecr"),qc.count_ops().get("measure"),res["asap_duration_ns"]),**out)
        rows.append(row);print(name,b,d,row["candidate"],row["results"][0],flush=True)
        a.out.write_text(json.dumps(dict(scope="Offline historical snapshot with synthetic common drift; exact location cert for d3 only.",co_design=code,rows=rows),indent=2)+"\n")
    grid=[]
    for b in "xz":
        s=native(b,3);c,r=physical(s,ideal_grid());m=matching(c);cert,t=certificate(c)
        grid.append(dict(basis=b,resources=r,result=sample(c,m,t,m,a.shots,20270121+(b=="z")),certificate=cert))
    print("grid complete",flush=True)
    lv=live()
    a.out.write_text(json.dumps(dict(scope="Offline historical snapshot with synthetic common drift; exact location cert for d3 only.",
                      co_design=code,rows=rows,counterfactual_grid=grid,live_logical=lv),indent=2)+"\n")
    print("logical complete",flush=True)

if __name__=="__main__":main()
