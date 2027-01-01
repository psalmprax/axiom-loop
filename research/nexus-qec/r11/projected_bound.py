"""Rigorous marginal-decoder error bound on actual routed categorical-noise circuits."""
import sys,json,hashlib,argparse,time
from pathlib import Path
from fractions import Fraction
import numpy as np
from async_trial import HERE,ROOT,BIN,profile
from campaign import read_binary
from hardware import native,upper95
from routed_stim import convert
from faults import signatures
from axiom_gtc.hardware_mass_bound import projected_locations,quantize,dense_lower,dense_claim
from apedp_dyn.nexus_hardware_r11 import verify_dense_mass

def choose(c,k,shots=16384):
    # Deterministic greedy selection with a finite training sample. Exact
    # certification below does not depend on training estimate being correct.
    d,y=c.compile_detector_sampler(seed=311437).sample(shots,separate_observables=True)
    y=y[:,0].astype(np.int64);n=d.shape[1];features=d.astype(np.int64);code=np.zeros(shots,dtype=np.int64);chosen=[]
    for i in range(min(k,n)):
        best=None
        for j in range(n):
            if j in chosen:continue
            u=code|(features[:,j]<<i)
            a=np.bincount(u+(y<<(i+1)),minlength=1<<(i+2)).reshape(2,-1)
            key=(int(np.maximum(a[0],a[1]).sum()),-j)
            if best is None or key>best[0]:best=(key,j,u)
        _,j,code=best;chosen.append(j)
    return chosen

def one(c,cfg,k,shots):
    t=time.process_time();chosen=choose(c,k)
    scale=1<<31;rows=[];decision=None
    for i,label in enumerate(("nominal","drift","correlated")):
        cc=profile(c,label);locs,_,n,o=signatures(cc);assert o==1
        q=quantize(projected_locations(locs,n,chosen),scale)
        mass=dense_lower(q,len(chosen)+1,scale)
        m=1<<len(chosen)
        if decision is None:decision=(mass[m:]>mass[:m]).astype(np.uint8)
        claim=dense_claim(mass,decision,scale)
        verify_dense_mass(locs,n,chosen,q,decision,scale,claim)
        ds,obs=cc.compile_detector_sampler(seed=311745+i).sample(shots,separate_observables=True)
        code=np.sum(ds[:,chosen].astype(np.int64)<<np.arange(len(chosen)),axis=1)
        fails=int(np.sum(decision[code]!=obs[:,0]))
        rows.append(dict(profile=label,locations=len(locs),selected_des=len(chosen),states=len(mass),
                         original_detectors=n,claim=claim,failure_upper=float(Fraction(claim["failure_upper"])),
                         retained_mass=float(Fraction(claim["retained_mass"])),shots=shots,failures=fails,upper95=upper95(fails,shots)))
    return dict(**cfg,chosen=chosen,scale=scale,decision_hex=decision.tobytes().hex(),decision_sha256=hashlib.sha256(decision.tobytes()).hexdigest(),
                cpu_seconds=time.process_time()-t,rows=rows)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--bits",type=int,default=12);p.add_argument("--shots",type=int,default=16384);a=p.parse_args()
    rows=[]
    for arch,pol in ((-1,"original"),(1,"all")):
        for b in "xz":
            file=BIN/f"async-a{arch}-{pol}-{b}.qpy";c=convert(read_binary(file),native(b,3))
            r=one(c,dict(architecture=arch,policy=pol,basis=b),a.bits,a.shots);rows.append(r)
            print(arch,b,r["chosen"],[(x["profile"],x["failure_upper"],x["retained_mass"],x["failures"]) for x in r["rows"]],flush=True)
            a.out.write_text(json.dumps(dict(scope="Exact model-conditioned integer lower-success proof; ignored syndrome bits marginalized; no physical-channel validity claim",rows=rows),indent=2)+"\n")
