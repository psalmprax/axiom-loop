"""Use the existing R6 transactional controller for a finite hardware/QEC duel."""
from functools import lru_cache
import hashlib,json,math,sys
from pathlib import Path
import numpy as np
from topology import HERE,ROOT,BIN
from hardware import native,decoder
from snapshot import timed_idle
from routed_stim import convert
from faults import certificate,matching,decode_safely,apply_lookup,signatures,masks
from axiom_gtc.hardware_posterior import posterior
from campaign import read_binary,scaled

SHOTS=4096
SCOPE="d3 historical Sherbrooke terminal X/Z, nominal + synthetic 25% Pauli drift, fixed per-axis paired-seed shot budget and resource metrics"

def baseline_config():return dict(architecture=-1,decoder="reference")

def canonical_config(x):
    if set(x)!={"architecture","decoder"} or type(x["architecture"])is not int or x["architecture"] not in (-1,0,1) or x["decoder"] not in ("reference","lookup","posterior"):
        raise ValueError("configuration domain")
    return dict(x)

def generate(round_index,inc):
    return [dict(architecture=a,decoder=d) for a in (-1,0,1) for d in ("reference","lookup","posterior")]

def path(a,b):
    if a==-1:return ROOT/"r9/binaries"/f"sherbrooke-{b}3.qpy"
    p=BIN/f"rotated-{b}3-p{a}.qpy"
    return p if p.exists() else p.with_suffix(".qpy.xz")

@lru_cache(maxsize=6)
def prepared(a,b):
    qc=read_binary(path(a,b));src=native(b,3);c=convert(qc,src)
    cert,lookup=certificate(c);m=matching(c);ref=decoder(src)
    _,r=timed_idle(qc,False)
    return c,ref,m,lookup,cert,dict(qubits=r["used_qubits"],ecr=int(qc.count_ops()["ecr"]),duration_ns=math.ceil(r["asap_duration_ns"]))

@lru_cache(maxsize=6)
def posterior_decision(a,b):
    c,*_=prepared(a,b)
    locs,_,n,o=signatures(c)
    _,dec,_=posterior(locs,n,o)
    return dec

def compute(config,seed):
    a=config["architecture"];mode=config["decoder"];strata={};rows=[]
    for b in "xz":
        c,ref,m,t,cert,res=prepared(a,b)
        for j,s in enumerate((1.,1.25)):
            det,obs=scaled(c,s).compile_detector_sampler(seed=seed+100*j+(b=="z")).sample(SHOTS,separate_observables=True)
            if mode=="posterior":
                v=posterior_decision(a,b)[np.asarray(masks(det),dtype=np.int64)].reshape(-1,1)
            else:
                v=decode_safely(m if mode=="lookup" and m is not None else ref,det,c.num_observables,mode=="lookup" and m is not None)
            if mode=="lookup":v=apply_lookup(v,det,t,c.num_observables)
            f=int(np.count_nonzero(np.any(v!=obs,axis=1)))
            strata[f"{b}-{j}"]=dict(fails=f,shots=SHOTS)
        rows.append(dict(basis=b,certificate_signature_sha256=cert["signature_sha256"],resources=res))
    resource={k:max(r["resources"][k] for r in rows) for k in rows[0]["resources"]}
    return dict(config=config,seed=seed,scope=SCOPE,strata=strata,rows=rows,resources=resource,
                empirical_error=dict(fails=sum(r["fails"] for r in strata.values()),shots=4*SHOTS))

def evaluate(config,seed,output_dir):
    x=compute(config,seed);data=json.dumps(x,sort_keys=True,separators=(",",":")).encode()
    (Path(output_dir)/"proof.json").write_bytes(data)
    return dict(x,artifacts={"proof.json":hashlib.sha256(data).hexdigest()})

def verify(config,seed,result,output_dir):
    x=compute(config,seed);data=json.dumps(x,sort_keys=True,separators=(",",":")).encode()
    return (Path(output_dir)/"proof.json").read_bytes()==data and result==dict(x,artifacts={"proof.json":hashlib.sha256(data).hexdigest()})

def source_paths():
    import stim,pymatching,numpy
    paths=[HERE/p for p in ("loop_adapter.py","topology.py","campaign.py","faults.py")]
    paths += [ROOT/"r9"/p for p in ("hardware.py","export.py","snapshot.py","routed_stim.py","profiles/sherbrooke-2025-02-26.json")]
    paths += [ROOT/"r8/compact.py",* [path(a,b) for a in (-1,0,1) for b in "xz"]]
    import apedp_dyn.nexus_qec_r10_hardware as checker
    import scientia_x.hardware_layout_search as ss
    import axiom_gtc.hardware_css_geometry as gg
    import nexus_hardware_physics as ph
    import axiom_gtc.hardware_posterior as hp
    import axiom_gtc.sparse_geometry_qec as sg
    paths += [Path(m.__file__) for m in (checker,ss,gg,ph,hp,sg,stim,pymatching,numpy)]
    return paths
