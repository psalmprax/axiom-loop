"""Transactional R6 proof-gated hardware optimization using fully frozen native binaries."""
import sys,hashlib,json,math
from pathlib import Path
from functools import lru_cache
import numpy as np
from async_trial import HERE,ROOT,BIN,profile,source_path,relax
from campaign import read_binary
from hardware import native
from snapshot import timed_idle
from routed_stim import convert
from faults import signatures,masks
from axiom_gtc.hardware_posterior import posterior

SHOTS=4096
SCOPE="historical snapshot ASAP categorical model; nominal, common 25% drift, correlated ZZ stress; frozen equal-method posterior; exact finite stratum census; no physical claim"
CONFIGS=((-1,"original"),(1,"all"),(1,"half"),(1,"round"))

def baseline_config():return dict(architecture=-1,policy="original")
def canonical_config(x):
    if set(x)!={"architecture","policy"} or type(x["architecture"])is not int or (x["architecture"],x["policy"]) not in CONFIGS:raise ValueError("configuration")
    return dict(x)
def generate(round_index,inc):
    return [dict(architecture=a,policy=p) for a,p in CONFIGS]

@lru_cache(maxsize=8)
def prepared(architecture,policy,b):
    fn=BIN/f"async-a{architecture}-{policy}-{b}.qpy"
    qc=read_binary(fn);source=native(b,3)
    # Verify the exact nonbarrier stream against the R9/R10 source.
    from async_trial import gate_stream
    if gate_stream(qc)!=gate_stream(relax(read_binary(source_path(architecture,b)),policy)):raise ValueError("binary gate stream")
    c=convert(qc,source);locs,_,n,o=signatures(c)
    matrix,decision,_=posterior(locs,n,o);del matrix
    _,tim=timed_idle(qc,False)
    res=dict(qubits=tim["used_qubits"],ecr=int(qc.count_ops()["ecr"]),duration_ns=math.ceil(tim["asap_duration_ns"]),
             posterior_states=1<<(n+o),location_alternatives=sum(len(x) for x in locs),
             fault_locations=len(locs))
    return c,decision,res

def compute(config,seed):
    a,p=config["architecture"],config["policy"];rows=[];strata={}
    for b in "xz":
        c,dec,resource=prepared(a,p,b)
        for i,k in enumerate(("nominal","drift","correlated")):
            d,y=profile(c,k).compile_detector_sampler(seed=seed+100*i+(b=="z")).sample(SHOTS,separate_observables=True)
            v=dec[np.asarray(masks(d),dtype=np.int64)]
            strata[f"{b}-{k}"]=dict(fails=int(np.sum(v!=y[:,0])),shots=SHOTS)
        rows.append(resource)
    res={k:max(r[k] for r in rows) for k in rows[0]}
    return dict(config=config,seed=seed,scope=SCOPE,strata=strata,resources=res,
                empirical_error=dict(fails=sum(r["fails"] for r in strata.values()),shots=6*SHOTS))

def evaluate(config,seed,output_dir):
    x=compute(config,seed);data=json.dumps(x,sort_keys=True,separators=(",",":")).encode()
    (Path(output_dir)/"proof.json").write_bytes(data)
    return dict(x,artifacts={"proof.json":hashlib.sha256(data).hexdigest()})
def verify(config,seed,result,output_dir):
    x=compute(config,seed);data=json.dumps(x,sort_keys=True,separators=(",",":")).encode()
    return (Path(output_dir)/"proof.json").read_bytes()==data and result==dict(x,artifacts={"proof.json":hashlib.sha256(data).hexdigest()})
def source_paths():
    import stim,numpy,pymatching
    import axiom_gtc.hardware_posterior as hp
    import apedp_dyn.nexus_qec_r10_hardware as checker
    paths=[HERE/"async_trial.py",* [HERE/"binaries"/f"async-a{a}-{p}-{b}.qpy" for a,p in CONFIGS for b in "xz"]]
    paths += [source_path(a,b) for a in (-1,1) for b in "xz"]
    paths += [ROOT/"r10"/x for x in ("topology.py","campaign.py","faults.py")]
    paths += [ROOT/"r9"/x for x in ("hardware.py","snapshot.py","routed_stim.py","export.py","profiles/sherbrooke-2025-02-26.json")]
    paths += [ROOT/"r8/compact.py",* [Path(m.__file__) for m in (stim,numpy,pymatching,hp,checker)]]
    return paths
